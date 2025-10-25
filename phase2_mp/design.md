# 詳細設計書 - AN-Encoding Source Transformer (Phase 2)

## 1. アーキテクチャ概要

### 1.1 システム構成図

```
┌─────────────────────────────────────────────────────────────┐
│                     TransformerPipeline                      │
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐ │
│  │ Preprocessor │ -> │    Parser    │ -> │ Symbol Table │ │
│  └──────────────┘    └──────────────┘    └──────────────┘ │
│                                                 ↑            │
│                                                 │            │
│  ┌──────────────────────────────────────────────┘           │
│  │                                                           │
│  │  AST Transformation Pipeline (順序重要)                   │
│  │                                                           │
│  ├──> 1. TypeConverter (型変換)                             │
│  ├──> 2. ValueEncoder (値エンコード)                        │
│  ├──> 3. OperationEncoder (演算エンコード)                  │
│  ├──> 4. PointerHandler (Phase 2新規: ポインタ処理)        │
│  ├──> 5. ArrayHandler (Phase 2新規: 配列処理)              │
│  ├──> 6. BitwiseHandler (Phase 2新規: ビット演算)          │
│  └──> 7. CheckInserter (チェック挿入強化)                  │
│                                                              │
│  ┌──────────────┐    ┌──────────────┐                      │
│  │ExternalFunc  │    │CodeGenerator │                      │
│  │Classifier    │    │(+ helpers)   │                      │
│  └──────────────┘    └──────────────┘                      │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 技術スタック

- **言語**: Python 3.9以降
- **主要ライブラリ**:
  - `pycparser`: C言語のパース・AST操作 (ローカルインストール済み)
  - `dataclasses`: データクラスによる型安全性
  - `typing`: 型ヒント
- **ツール**:
  - `pytest`: ユニット・統合テスト
  - `gcc`: プリプロセッサおよびコンパイル
- **Phase 1からの継続**:
  - 既存のパイプラインアーキテクチャを維持
  - SymbolTableを拡張
  - Visitorパターンによる段階的AST変換

---

## 2. コンポーネント設計

### 2.1 コンポーネント一覧

| コンポーネント名         | 責務                                      | Phase | 依存関係                               |
| ------------------------ | ----------------------------------------- | ----- | -------------------------------------- |
| TransformerPipeline      | 全体のオーケストレーション                | 1     | 全コンポーネント                       |
| SymbolTable              | シンボル情報管理（拡張）                  | 1+2   | なし                                   |
| Preprocessor             | Cプリプロセッサ実行                       | 1     | なし                                   |
| Parser                   | pycparserによるAST生成                    | 1     | pycparser                              |
| TypeConverter            | 型変換（拡張）                            | 1+2   | SymbolTable                            |
| ValueEncoder             | 値エンコード（変更なし）                  | 1     | SymbolTable                            |
| OperationEncoder         | 演算エンコード（変更なし）                | 1     | SymbolTable                            |
| **PointerHandler**       | **ポインタ保護処理（新規）**              | 2     | SymbolTable, TypeConverter             |
| **ArrayHandler**         | **配列サポート（新規）**                  | 2     | SymbolTable, TypeConverter             |
| **BitwiseHandler**       | **ビット演算処理（新規）**                | 2     | SymbolTable                            |
| **ExternalFuncClassifier** | **外部関数識別（新規）**                | 2     | SymbolTable                            |
| CheckInserter            | チェック挿入（強化）                      | 1+2   | SymbolTable, PointerHandler, ArrayHandler |
| CodeGenerator            | Cコード生成（ヘルパー関数追加）           | 1+2   | なし                                   |

### 2.2 各コンポーネントの詳細

#### 2.2.1 SymbolTable（拡張）

**目的**: Phase 2でポインタ・配列・関数情報を管理

**拡張データ構造**:

```python
from dataclasses import dataclass
from typing import Optional, List, Tuple

@dataclass
class SymbolInfo:
    # Phase 1フィールド
    name: str
    original_type: TypeKind
    encoded_type: TypeKind
    is_encoded: bool = True
    is_function_param: bool = False

    # Phase 2 新規フィールド
    is_pointer: bool = False           # ポインタかどうか
    pointer_level: int = 0             # Phase 2では0または1
    pointed_type: Optional[str] = None # 指している型（元の型）
    pointed_encoded_type: Optional[str] = None # 指している型（エンコード後）

    is_array: bool = False             # 配列かどうか
    array_dimensions: Optional[List[int]] = None  # 各次元のサイズ
    element_type: Optional[str] = None  # 要素の型（元の型）
    element_encoded_type: Optional[str] = None # 要素の型（エンコード後）

@dataclass
class FunctionInfo:
    name: str
    return_type: str
    parameters: List[Tuple[str, str]]  # (名前, 型)
    is_external: bool = False          # 外部関数かどうか
    is_defined: bool = False           # 定義が存在するか
```

**新規メソッド**:

```python
class SymbolTable:
    def __init__(self):
        self._symbols: dict[str, SymbolInfo] = {}
        self._functions: dict[str, FunctionInfo] = {}  # 新規
        self._scope_stack: list[set[str]] = [set()]

    # 関数情報管理
    def add_function(self, func_info: FunctionInfo) -> None: ...
    def get_function(self, name: str) -> Optional[FunctionInfo]: ...
    def is_external_function(self, name: str) -> bool: ...

    # ポインタ情報
    def is_pointer(self, name: str) -> bool: ...
    def get_pointer_level(self, name: str) -> int: ...
    def get_pointed_type(self, name: str) -> Optional[str]: ...

    # 配列情報
    def is_array(self, name: str) -> bool: ...
    def get_array_dimensions(self, name: str) -> Optional[List[int]]: ...
    def get_element_type(self, name: str) -> Optional[str]: ...
```

**実装方針**:
- Phase 1の既存機能を壊さない
- 新規フィールドはOptionalにしてデフォルト値を提供
- 後方互換性を維持

---

#### 2.2.2 TypeConverter（拡張）

**Phase 2での拡張内容**:

1. **ポインタ型の変換**: `int*` → `long long*`
2. **配列要素型の変換**: `int arr[10]` → `long long arr[10]`
3. **多次元配列のサポート**: `int m[3][4]` → `long long m[3][4]`

**新規メソッド**:

```python
class TypeConverter(c_ast.NodeVisitor):
    def visit_PtrDecl(self, node: c_ast.PtrDecl) -> c_ast.PtrDecl:
        """
        ポインタ宣言の型変換

        処理:
        1. 指している型を変換
        2. SymbolTableにポインタ情報を登録
        """
        ...

    def visit_ArrayDecl(self, node: c_ast.ArrayDecl) -> c_ast.ArrayDecl:
        """
        配列宣言の型変換

        処理:
        1. 要素型を変換
        2. 配列次元情報をSymbolTableに登録
        """
        ...

    def convert_pointer_type(self, ptr_node: c_ast.PtrDecl) -> c_ast.PtrDecl:
        """ポインタ型を再帰的に変換"""
        ...

    def convert_array_type(self, arr_node: c_ast.ArrayDecl) -> c_ast.ArrayDecl:
        """配列型を再帰的に変換"""
        ...
```

**変換例**:

```c
// 元のコード
int *p;
int arr[10];
int matrix[3][4];

// 変換後
long long *p;
long long arr[10];
long long matrix[3][4];
```

---

#### 2.2.3 PointerHandler（新規）

**目的**: ポインタの宣言・初期化・デリファレンス・演算を処理

**公開インターフェース**:

```python
class PointerHandler(c_ast.NodeVisitor):
    def __init__(self, symbol_table: SymbolTable):
        self.symbol_table = symbol_table

    def visit_UnaryOp(self, node: c_ast.UnaryOp):
        """
        単項演算子の処理
        - アドレス演算子 &: ポインタ初期化
        - デリファレンス *: load/store操作
        """
        ...

    def visit_Assignment(self, node: c_ast.Assignment):
        """
        代入文の処理
        - デリファレンスへのstore: *p = value
        - チェック挿入のマーキング
        """
        ...

    def visit_BinaryOp(self, node: c_ast.BinaryOp):
        """
        ポインタ演算の処理
        - ポインタ加算: p + n
        - ポインタ減算: p - n, p1 - p2
        """
        ...
```

**内部実装方針**:

1. **ポインタ初期化**: `int *p = &x;` → `long long *p = &x_enc;`
   - アドレス演算子&の右辺変数名を変換（Phase 1で既にエンコード済み変数名に）
   - 型はTypeConverterで既に変換済み

2. **Load操作**: `y = *p;`
   - デリファレンス後にチェック挿入のマーキング
   - CheckInserterで後処理

3. **Store操作**: `*p = 20;`
   - 代入値のエンコード（ValueEncoderで処理済み）
   - Store前のチェック挿入マーキング

4. **ポインタ演算**: `p++`, `p + n`, `p1 - p2`
   - 型が変わるため要素サイズは自動調整される
   - 特別な処理は不要（C言語の意味論に従う）

**変換例**:

```c
// 元のコード
int x = 10;
int *p = &x;
int y = *p;
*p = 20;

// 変換後のAST（イメージ）
long long x_enc = 10 * A;
long long *p = &x_enc;

// load操作
long long y_enc = *p;
an_assert(y_enc % A == 0);  // CheckInserterで挿入

// store操作
long long tmp_enc = 20 * A;
an_assert(tmp_enc % A == 0);  // CheckInserterで挿入
*p = tmp_enc;
```

---

#### 2.2.4 ArrayHandler（新規）

**目的**: 配列の宣言・初期化・アクセス（添字演算子）を処理

**公開インターフェース**:

```python
class ArrayHandler(c_ast.NodeVisitor):
    def __init__(self, symbol_table: SymbolTable):
        self.symbol_table = symbol_table

    def visit_InitList(self, node: c_ast.InitList):
        """
        配列初期化リストの処理
        - 各要素をエンコード（ValueEncoderと連携）
        """
        ...

    def visit_ArrayRef(self, node: c_ast.ArrayRef):
        """
        配列アクセスの処理
        - load: arr[i]
        - store: arr[i] = value
        - チェック挿入のマーキング
        """
        ...

    def handle_multidimensional_array(self, node: c_ast.ArrayRef):
        """多次元配列アクセスの処理"""
        ...
```

**内部実装方針**:

1. **配列宣言**: TypeConverterで既に処理済み
2. **配列初期化**: 各要素をVisitしてエンコード
3. **配列アクセス（load）**: `x = arr[i];`
   - load後のチェックマーキング
4. **配列アクセス（store）**: `arr[i] = 10;`
   - store前のチェックマーキング
5. **多次元配列**: `matrix[i][j]` を再帰的に処理

**重要な注意点**:
- 配列のインデックス`i`はエンコードしない（通常の整数値）
- 配列名（ベースアドレス）はエンコードしない
- 各要素がエンコードされた値を保持

**変換例**:

```c
// 元のコード
int arr[] = {1, 2, 3};
int x = arr[0];
arr[1] = 10;

// 変換後のAST（イメージ）
long long arr[] = {1 * A, 2 * A, 3 * A};

long long x_enc = arr[0];
an_assert(x_enc % A == 0);  // CheckInserterで挿入

long long tmp_enc = 10 * A;
an_assert(tmp_enc % A == 0);  // CheckInserterで挿入
arr[1] = tmp_enc;
```

---

#### 2.2.5 BitwiseHandler（新規）

**目的**: ビット演算をデコード→演算→エンコードパターンに変換

**公開インターフェース**:

```python
class BitwiseHandler(c_ast.NodeVisitor):
    def __init__(self, symbol_table: SymbolTable):
        self.symbol_table = symbol_table
        self.in_bitwise_context = False

    def visit_BinaryOp(self, node: c_ast.BinaryOp):
        """
        ビット演算の検出と変換
        - &, |, ^, <<, >> の処理
        """
        ...

    def visit_UnaryOp(self, node: c_ast.UnaryOp):
        """
        単項ビット演算の処理
        - ~a の処理
        """
        ...

    def create_decode_encode_pattern(
        self,
        op: str,
        left: c_ast.Node,
        right: c_ast.Node
    ) -> c_ast.Compound:
        """
        デコード→演算→エンコードパターンの生成

        例: a & b を以下に変換
        {
            an_assert(a_enc % A == 0);
            an_assert(b_enc % A == 0);
            long long a_decoded = a_enc / A;
            long long b_decoded = b_enc / A;
            long long result_decoded = a_decoded & b_decoded;
            long long result_enc = result_decoded * A;
        }
        """
        ...
```

**内部実装方針**:

1. **ビット演算子の検出**: BinaryOpのopフィールドをチェック
   - サポート: `&`, `|`, `^`, `~`, `<<`, `>>`

2. **変換パターン**:
   ```python
   # a & b を変換
   # 1. デコード
   an_assert(a_enc % A == 0)
   a_decoded = a_enc / A
   an_assert(b_enc % A == 0)
   b_decoded = b_enc / A

   # 2. 演算
   result_decoded = a_decoded & b_decoded

   # 3. エンコード
   result_enc = result_decoded * A
   ```

3. **シフト演算の特別扱い**: シフト量はエンコードしない
   ```c
   // a << n の場合
   an_assert(a_enc % A == 0);
   a_decoded = a_enc / A;
   result_decoded = a_decoded << n;  // nはそのまま
   result_enc = result_decoded * A;
   ```

4. **型整合性**: 元の型にキャストしてビット幅を維持
   ```c
   // int型の場合
   int a_decoded = (int)(a_enc / A);
   int b_decoded = (int)(b_enc / A);
   int result_decoded = a_decoded & b_decoded;
   long long result_enc = (long long)result_decoded * A;
   ```

**変換例**:

```c
// 元のコード
int c = a & b;

// 変換後（簡略版）
an_assert(a_enc % A == 0);
an_assert(b_enc % A == 0);
long long a_decoded = a_enc / A;
long long b_decoded = b_enc / A;
long long c_decoded = a_decoded & b_decoded;
long long c_enc = c_decoded * A;
```

---

#### 2.2.6 ExternalFuncClassifier（新規）

**目的**: ユーザー定義関数と外部関数を識別し、外部関数呼び出しを変換

**公開インターフェース**:

```python
class ExternalFuncClassifier:
    # 標準ライブラリ関数のホワイトリスト
    EXTERNAL_FUNCTIONS = {
        # I/O
        'printf', 'fprintf', 'sprintf', 'scanf', 'fscanf', 'sscanf',
        'puts', 'gets', 'fgets', 'fputs',
        # 数学
        'abs', 'fabs', 'sqrt', 'pow', 'sin', 'cos', 'tan', 'exp', 'log',
        # メモリ
        'malloc', 'calloc', 'realloc', 'free', 'memcpy', 'memset', 'memmove',
        # 文字列
        'strlen', 'strcpy', 'strncpy', 'strcmp', 'strncmp', 'strcat', 'strncat',
    }

    def __init__(self, symbol_table: SymbolTable):
        self.symbol_table = symbol_table

    def classify_function(self, name: str) -> bool:
        """
        関数が外部関数かどうかを判定

        判定ロジック:
        1. ホワイトリストに含まれる → 外部関数
        2. SymbolTableに定義がある → ユーザー定義関数
        3. それ以外 → ユーザー定義関数（保守的）
        """
        ...

    def transform_external_call(self, call_node: c_ast.FuncCall) -> c_ast.Node:
        """
        外部関数呼び出しの変換

        パターン:
        - printf: 引数をデコード、フォーマット文字列変換
        - scanf: 一時変数生成、エンコード
        - abs等: 引数デコード、戻り値エンコード
        """
        ...

    def convert_format_string(self, format_str: str) -> str:
        """
        フォーマット文字列の変換
        %d -> %lld, %x -> %llx, %u -> %llu
        """
        ...
```

**内部実装方針**:

1. **関数定義の収集**: 最初のパスでFuncDefを収集
2. **関数呼び出しの変換**: 2回目のパスでFuncCallを変換

3. **パターン1: printf系**
   ```c
   // 元: printf("x = %d\n", x);
   // 変換: printf("x = %lld\n", an_decode(x_enc));
   ```

4. **パターン2: scanf系**
   ```c
   // 元: scanf("%d", &x);
   // 変換:
   {
       long long __an_tmp;
       scanf("%lld", &__an_tmp);
       x_enc = an_encode(__an_tmp);
   }
   ```

5. **パターン3: 戻り値を持つ関数**
   ```c
   // 元: int y = abs(x);
   // 変換: long long y_enc = an_encode(abs(an_decode(x_enc)));
   ```

**変換例**:

```c
// 元のコード
int x = 42;
printf("x = %d\n", x);

int y = abs(-15);

// 変換後
long long x_enc = 42 * A;
printf("x = %lld\n", an_decode(x_enc));

long long y_enc = an_encode(abs(an_decode(-15 * A)));
```

---

#### 2.2.7 CheckInserter（強化）

**Phase 2での強化内容**:

1. **load操作直後のチェック**
   - ポインタデリファレンス: `*p`
   - 配列アクセス: `arr[i]`

2. **store操作前のチェック**
   - ポインタへのstore: `*p = value`
   - 配列へのstore: `arr[i] = value`

3. **デコード操作前のチェック**
   - ビット演算前
   - 外部関数呼び出し前

**新規メソッド**:

```python
class CheckInserter(c_ast.NodeVisitor):
    def insert_load_check(self, node: c_ast.Node) -> c_ast.Compound:
        """
        load操作直後にチェックを挿入

        例: y = *p; を以下に変換
        {
            long long y_enc = *p;
            an_assert(y_enc % A == 0);
        }
        """
        ...

    def insert_store_check(self, node: c_ast.Assignment) -> c_ast.Compound:
        """
        store操作前にチェックを挿入

        例: *p = value; を以下に変換
        {
            an_assert(value_enc % A == 0);
            *p = value_enc;
        }
        """
        ...

    def insert_decode_check(self, node: c_ast.Node) -> c_ast.FuncCall:
        """
        デコード前にチェックを挿入（an_decode関数内で実施）
        """
        ...
```

---

#### 2.2.8 CodeGenerator（拡張）

**Phase 2での拡張内容**:

1. **ヘルパー関数の追加生成**:
   - `an_encode(long long x)`: エンコード
   - `an_decode(long long x_enc)`: デコード（チェック込み）
   - `an_assert(long long check_value)`: チェック

**ヘルパー関数の定義**:

```c
#define AN_A 58659

static inline long long an_encode(long long x) {
    return x * AN_A;
}

static inline long long an_decode(long long x_enc) {
    an_assert(x_enc % AN_A == 0);
    return x_enc / AN_A;
}

static inline void an_assert(long long check_value) {
    if (check_value % AN_A != 0) {
        fprintf(stderr, "AN-Encoding Error: Invalid code word detected!\n");
        exit(142);  // AN_ERROR_CODE
    }
}
```

**実装方針**:
- Phase 1のヘルパー関数定義を拡張
- `include_helpers=True`の場合に自動挿入
- `#include <stdio.h>`と`#include <stdlib.h>`を自動追加

---

## 3. データフロー

### 3.1 データフロー図

```
Input C File
    │
    ↓
[Preprocessor] ─── gcc -E
    │
    ↓
Preprocessed C Code
    │
    ↓
[Parser] ─── pycparser
    │
    ↓
AST (pycparser.c_ast)
    │
    ↓
┌───────────────────────────────────────┐
│ AST Transformation Pipeline           │
│                                        │
│ 1. [TypeConverter]                    │
│    - int → long long                  │
│    - int* → long long*                │
│    - int arr[N] → long long arr[N]    │
│    ↓                                   │
│ 2. [ValueEncoder]                     │
│    - 定数: n → n * A                  │
│    - 初期化: x = 5 → x = 5 * A        │
│    ↓                                   │
│ 3. [OperationEncoder]                 │
│    - 乗算: a * b → (a * b) / A        │
│    - 除算: a / b → (a * A) / b        │
│    ↓                                   │
│ 4. [PointerHandler]                   │
│    - ポインタ初期化                    │
│    - デリファレンスのマーキング        │
│    ↓                                   │
│ 5. [ArrayHandler]                     │
│    - 配列初期化                        │
│    - 配列アクセスのマーキング          │
│    ↓                                   │
│ 6. [BitwiseHandler]                   │
│    - デコード→演算→エンコード          │
│    ↓                                   │
│ 7. [ExternalFuncClassifier]           │
│    - 外部関数呼び出し変換              │
│    ↓                                   │
│ 8. [CheckInserter]                    │
│    - load/store/decode前のチェック挿入 │
└───────────────────────────────────────┘
    │
    ↓
Transformed AST
    │
    ↓
[CodeGenerator]
    │
    ↓
Output C File (with helpers)
```

### 3.2 データ変換の詳細

#### 入力データ形式
- C99準拠のソースコード
- pycparserでパース可能な範囲
- プリプロセッサディレクティブを含む

#### 処理過程

1. **プリプロセス**: マクロ展開、`#include`展開
2. **パース**: AST生成
3. **型変換**: 整数型→大きな型、ポインタ型変換、配列型変換
4. **値エンコード**: 定数・初期化値をエンコード
5. **演算エンコード**: 乗算・除算を変換
6. **ポインタ処理**: ポインタ操作の処理
7. **配列処理**: 配列アクセスの処理
8. **ビット演算処理**: デコード→演算→エンコード
9. **外部関数処理**: 外部関数呼び出しの変換
10. **チェック挿入**: load/store/decode前のチェック
11. **コード生成**: 変換後のCコードとヘルパー関数

#### 出力データ形式
- AN-encodedなCソースコード
- ヘルパーマクロ・関数を含む
- コンパイル可能なC99コード

---

## 4. APIインターフェース

### 4.1 内部API

#### TransformerPipeline

```python
class TransformerPipeline:
    def __init__(self, config: Optional[TransformConfig] = None):
        """パイプライン初期化"""
        ...

    def transform(self, input_file: Path, output_file: Path) -> bool:
        """ファイル変換（メインAPI）"""
        ...

    def transform_string(self, code: str) -> str:
        """文字列変換（テスト用）"""
        ...
```

#### SymbolTable

```python
class SymbolTable:
    # Phase 1 API（変更なし）
    def add_symbol(self, symbol: SymbolInfo) -> None: ...
    def get_symbol(self, name: str) -> Optional[SymbolInfo]: ...
    def enter_scope(self) -> None: ...
    def exit_scope(self) -> None: ...

    # Phase 2 新規API
    def add_function(self, func_info: FunctionInfo) -> None: ...
    def get_function(self, name: str) -> Optional[FunctionInfo]: ...
    def is_external_function(self, name: str) -> bool: ...
    def is_pointer(self, name: str) -> bool: ...
    def is_array(self, name: str) -> bool: ...
```

### 4.2 外部API

#### CLI（コマンドラインインターフェース）

```bash
# 基本的な変換
an-transformer input.c -o output.c

# エンコード定数を指定（Phase 2では未実装）
# an-transformer input.c -o output.c --encoding-constant 58659

# チェックを無効化
an-transformer input.c -o output.c --no-checks

# プリプロセッサパスを指定
an-transformer input.c -o output.c --cpp-path gcc
```

---

## 5. エラーハンドリング

### 5.1 エラー分類

#### 5.1.1 パース時エラー

- **原因**: C構文エラー、pycparser非対応構文
- **対処**:
  - 詳細なエラーメッセージ表示
  - ソースコードの該当行を提示
  - プリプロセッサ出力を保存（デバッグ用）

#### 5.1.2 変換時エラー

- **原因**: AST変換中の予期しないノード構造
- **対処**:
  - エラー箇所のAST構造をログ出力
  - 変換をスキップして警告（可能な場合）
  - トレースバックを表示

#### 5.1.3 実行時エラー（生成コード）

- **AN-Encodingエラー**: 不正なコードワード検出
  - `an_assert`で検出
  - `stderr`にエラーメッセージ
  - `exit(142)`で終了

#### 5.1.4 未サポート機能

- **Phase 2対象外の機能**: 多重ポインタ、関数ポインタ、構造体等
- **対処**:
  - 警告メッセージ表示
  - 変換をスキップ（元のコードを維持）
  - ドキュメントで制限事項を明記

### 5.2 エラー通知とログ戦略

```python
import logging

# ログレベル
# - DEBUG: AST変換の詳細
# - INFO: 変換ステップの進行状況
# - WARNING: 未サポート機能の検出
# - ERROR: 変換失敗

logger = logging.getLogger('an_transformer')
```

**ログ出力例**:

```
[INFO] [1/4] Preprocessing input.c...
[INFO] [2/4] Parsing...
[INFO] [3/4] Transforming AST...
[INFO]   - Converting types...
[INFO]   - Encoding values...
[INFO]   - Encoding operations...
[INFO]   - Handling pointers...
[INFO]   - Handling arrays...
[WARNING]   - Skipping unsupported feature: function pointer at line 42
[INFO]   - Handling bitwise operations...
[INFO]   - Classifying external functions...
[INFO]   - Inserting checks...
[INFO] [4/4] Generating code to output.c...
[INFO] ✓ Transformation completed successfully!
```

---

## 6. セキュリティ設計

### 6.1 入力検証

- **Cソースコードの検証**: pycparserによる構文チェック
- **プリプロセッサの安全な実行**: サブプロセスでgcc実行、タイムアウト設定
- **ファイルパスの検証**: パストラバーサル攻撃の防止

### 6.2 データ保護

- **一時ファイルの管理**: プリプロセス後のファイルは処理後に削除
- **機密情報の扱い**: ユーザーコードにアクセスするが、外部送信なし

---

## 7. テスト設計

**詳細なテスト設計については、`/test-design`コマンドを実行してテスト設計書を作成してください。**

テスト設計書では以下の内容を定義します:

- 正常系・異常系・境界値テストケース
- テストデータ設計
- パフォーマンス・セキュリティテスト
- 自動化戦略

### 7.1 Phase 2のテスト目標

- **Phase 1回帰テスト**: 132個全て成功
- **Phase 2ユニットテスト**: 125個以上
- **Phase 2統合テスト**: 25個以上
- **合計**: 282個以上

### 7.2 テストカテゴリ

1. **ポインタテスト**: 35ユニット + 5統合 = 40個
2. **配列テスト**: 35ユニット + 5統合 = 40個
3. **ビット演算テスト**: 20ユニット + 5統合 = 25個
4. **外部関数テスト**: 20ユニット + 5統合 = 25個
5. **チェック挿入テスト**: 15ユニット = 15個

---

## 8. パフォーマンス最適化

### 8.1 想定される負荷

- **変換速度**: 1000行のプログラムを1秒以内に変換
- **実行時オーバーヘッド**: 5× - 10× を許容範囲とする
  - 論文値: 3.6× - 9.9× (Configuration A)
- **メモリオーバーヘッド**: 約2倍 (int → long long)

### 8.2 最適化方針

#### 8.2.1 変換時の最適化

- **AST走査の最適化**: 不要な再訪問を避ける
- **シンボルテーブルの効率化**: dict使用による高速検索
- **冗長な変換の回避**: 既に変換済みノードをマーキング

#### 8.2.2 生成コードの最適化

Phase 2では実装しない（Phase 3で検討）:

- 冗長なチェックの削除
- データフロー解析による最適化
- インライン展開

#### 8.2.3 測定とベンチマーク

```python
# ベンチマーク測定
import time

def benchmark_transform(input_file: Path):
    start = time.time()
    pipeline.transform(input_file, output_file)
    elapsed = time.time() - start
    print(f"Transformation time: {elapsed:.2f}s")
```

---

## 9. デプロイメント

### 9.1 デプロイ構成

Phase 2はローカル開発ツールとして使用:

```
/Users/aoikida/Desktop/encoding/
├── src/
│   └── an_transformer/
│       ├── __init__.py
│       ├── pipeline.py
│       ├── symbol_table.py
│       ├── type_converter.py
│       ├── value_encoder.py
│       ├── operation_encoder.py
│       ├── pointer_handler.py      # 新規
│       ├── array_handler.py        # 新規
│       ├── bitwise_handler.py      # 新規
│       ├── external_func_classifier.py  # 新規
│       ├── check_inserter.py
│       └── code_generator.py
├── tests/
│   ├── unit/
│   │   ├── test_pointer_handler.py  # 新規
│   │   ├── test_array_handler.py    # 新規
│   │   ├── test_bitwise_handler.py  # 新規
│   │   └── test_external_func.py    # 新規
│   └── integration/
│       ├── test_pointer.py          # 新規
│       ├── test_array.py            # 新規
│       ├── test_bitwise.py          # 新規
│       └── test_external.py         # 新規
└── pycparser/  # ローカルインストール
```

### 9.2 設定管理

```python
# TransformConfig（拡張）
@dataclass
class TransformConfig:
    encoding_constant: int = 58659
    enable_checks: bool = True
    preprocessor_config: Optional[PreprocessorConfig] = None

    # Phase 2で追加検討（未実装）
    # check_level: str = "configuration_a"  # Phase 3以降
    # optimize_checks: bool = False         # Phase 3以降
```

---

## 10. 実装上の注意事項

### 10.1 Phase 1との互換性

- **既存テストの維持**: Phase 1の132個のテストが全て成功すること
- **既存APIの非破壊**: SymbolTableやTypeConverterの既存メソッドを変更しない
- **段階的な拡張**: 新規フィールドはOptionalにしてデフォルト値を提供

### 10.2 AST変換の順序

**重要**: 変換の順序は固定されている:

1. TypeConverter（型変換が最初）
2. ValueEncoder（値エンコード）
3. OperationEncoder（演算エンコード）
4. **PointerHandler（新規: ポインタ処理）**
5. **ArrayHandler（新規: 配列処理）**
6. **BitwiseHandler（新規: ビット演算）**
7. **ExternalFuncClassifier（新規: 外部関数）**
8. CheckInserter（チェック挿入が最後）

この順序を変更すると、変換結果が不正になる可能性がある。

### 10.3 pycparserの制限への対応

- **C99のサブセットのみ**: GCC拡張構文は一部未サポート
- **プリプロセッサ必須**: `#include`や`#define`を事前展開
- **fake_libc_includeの使用**: システムヘッダのパースを回避

### 10.4 ポインタ値のエンコードについて

**Phase 2では実装しない**:

- ポインタ値自体のエンコード（アドレスのエンコード）
- 理由: 技術的に困難、Cソースレベル変換の限界

**Phase 2で実装する**:

- ポインタが指すデータのエンコード
- デリファレンス時のチェック

### 10.5 配列インデックスのエンコード

**重要**: 配列のインデックスはエンコードしない

```c
// 正しい変換
int i = 5;              // → long long i_enc = 5 * A;
int x = arr[i];         // → long long x_enc = arr[i];  (iはそのまま使う)

// 誤った変換（してはいけない）
int x = arr[i];         // → long long x_enc = arr[i_enc];  ❌
```

理由: 配列アクセスの意味論を保つため

### 10.6 ビット演算のオーバーヘッド

ビット演算はデコード・エンコードが必要なため、大幅なオーバーヘッドが発生する:

- 警告メッセージの表示を検討
- パフォーマンスクリティカルな箇所では使用を避けるよう推奨

### 10.7 外部関数の識別精度

保守的なアプローチ:

- 不明な関数はユーザー定義関数として扱う
- ホワイトリストの充実が重要
- 将来的にコマンドラインオプションでカスタマイズ可能に

### 10.8 エラーメッセージの品質

ユーザーフレンドリーなエラーメッセージ:

```python
# 良い例
raise TransformError(
    f"Unsupported feature at {node.coord}: "
    f"Multi-level pointers (int**) are not supported in Phase 2. "
    f"Please use single-level pointers or wait for Phase 3."
)

# 悪い例
raise Exception("Error at line 42")
```

### 10.9 テストの重要性

- **TDD（テスト駆動開発）を推奨**: テストを先に書いてから実装
- **回帰テストの自動化**: Phase 1のテストが壊れないことを確認
- **統合テストの充実**: 実際のプログラムでの動作確認

### 10.10 ドキュメンテーション

- **docstringの必須化**: 全てのクラス・メソッドにdocstring
- **制限事項の明記**: 対象外機能を明確に記載
- **使用例の提供**: READMEに実用的な例を追加

---

## 11. 実装スケジュール

Phase 2の実装は8-12週間を想定（要件定義書のStage 0-5に従う）:

### Stage 0: 準備とリファクタリング (1週間)
- SymbolTableの拡張
- テストフレームワークの拡張
- ヘルパー関数生成の準備

### Stage 1: ポインタ保護 (2-3週間)
- Milestone 1.1: ポインタ宣言と初期化
- Milestone 1.2: ポインタデリファレンス
- Milestone 1.3: ポインタ演算

### Stage 2: 配列サポート (2-3週間)
- Milestone 2.1: 1次元配列
- Milestone 2.2: 多次元配列
- Milestone 2.3: 配列とポインタの関係

### Stage 3: ビット演算 (1-2週間)
- Milestone 3.1: 基本ビット演算
- Milestone 3.2: シフト演算

### Stage 4: 外部関数 (1-2週間)
- Milestone 4.1: 関数識別ロジック
- Milestone 4.2: ラッパー生成

### Stage 5: 統合・最適化・ドキュメント (1-2週間)
- Milestone 5.1: 全機能の統合
- Milestone 5.2: パフォーマンス測定
- Milestone 5.3: ドキュメント整備
- Milestone 5.4: 最終確認

---

## 12. 付録

### 12.1 用語集

- **AN-encoding**: Arithmetic Noise encoding（算術ノイズエンコーディング）
- **Configuration A**: 論文で定義された最も厳格なチェック設定
- **load操作**: メモリからの読み込み（デリファレンス、配列アクセス）
- **store操作**: メモリへの書き込み（デリファレンス、配列アクセス）
- **簡易版ポインタ保護**: ポインタ値自体ではなく、ポインタが指すデータのみを保護

### 12.2 参考文献

- 要件定義書: `.tmp/requirements.md`
- Phase 1実装: `src/an_transformer/`
- pycparser公式ドキュメント: https://github.com/eliben/pycparser

### 12.3 設計上の決定事項

| 項目                     | 決定内容                                       | 理由                           |
| ------------------------ | ---------------------------------------------- | ------------------------------ |
| ポインタ値のエンコード   | Phase 2では実装しない                          | 技術的困難、実装可能性を優先   |
| 配列インデックス         | エンコードしない                               | 配列アクセスの意味論を保つ     |
| ビット演算               | デコード→演算→エンコード                       | AN-encodingの数学的制約        |
| 外部関数識別             | ホワイトリスト + 保守的判定                    | 精度と安全性のバランス         |
| チェック最適化           | Phase 2では実装しない                          | 複雑度削減、Phase 3で実装      |
| エンコード定数A          | 固定値58659                                    | Phase 2の簡素化                |
| 変換順序                 | 固定（要件定義書に明記）                       | 変換結果の正確性保証           |
| エラーハンドリング       | 警告表示 + スキップ（可能な場合）              | ユーザビリティ優先             |

---

**設計書作成日**: 2025-10-25
**バージョン**: v1.0
**作成者**: Claude (Sonnet 4.5)
**承認待ち**: ユーザーレビュー
