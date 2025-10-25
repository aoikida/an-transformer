# 詳細設計書 - AN-Encoding Source Transformer (Phase 1: MVP)

## 1. アーキテクチャ概要

### 1.1 システム構成図

```
┌─────────────────────────────────────────────────────────────────┐
│                     AN-Encoding Transformer                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Input: C Source File (original.c)                              │
│           ↓                                                      │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ 1. Preprocessor (cpp -E)                                   │ │
│  │    - Macro expansion                                       │ │
│  │    - #include processing                                   │ │
│  └────────────────────────────────────────────────────────────┘ │
│           ↓                                                      │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ 2. Parser (pycparser)                                      │ │
│  │    - Parse preprocessed C code                             │ │
│  │    - Generate AST                                          │ │
│  └────────────────────────────────────────────────────────────┘ │
│           ↓                                                      │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ 3. AST Transformer Pipeline                                │ │
│  │    ┌──────────────────────────────────────────────────┐    │ │
│  │    │ 3.1 TypeConverter                                │    │ │
│  │    │     - int → long long                            │    │ │
│  │    │     - char/short → int                           │    │ │
│  │    └──────────────────────────────────────────────────┘    │ │
│  │    ┌──────────────────────────────────────────────────┐    │ │
│  │    │ 3.2 ValueEncoder                                 │    │ │
│  │    │     - Constants: n → n * A                       │    │ │
│  │    │     - Variables: track encoded state             │    │ │
│  │    └──────────────────────────────────────────────────┘    │ │
│  │    ┌──────────────────────────────────────────────────┐    │ │
│  │    │ 3.3 OperationEncoder                             │    │ │
│  │    │     - +, - : keep as-is                          │    │ │
│  │    │     - * : add division by A                      │    │ │
│  │    │     - / : add multiplication by A                │    │ │
│  │    └──────────────────────────────────────────────────┘    │ │
│  │    ┌──────────────────────────────────────────────────┐    │ │
│  │    │ 3.4 FunctionTransformer                          │    │ │
│  │    │     - Transform user-defined functions           │    │ │
│  │    │     - Encode parameters and return values        │    │ │
│  │    └──────────────────────────────────────────────────┘    │ │
│  │    ┌──────────────────────────────────────────────────┐    │ │
│  │    │ 3.5 CheckInserter                                │    │ │
│  │    │     - Insert checks before decode                │    │ │
│  │    └──────────────────────────────────────────────────┘    │ │
│  └────────────────────────────────────────────────────────────┘ │
│           ↓                                                      │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ 4. Code Generator (CGenerator)                             │ │
│  │    - Convert transformed AST to C code                     │ │
│  │    - Insert helper functions (an_assert, decode, encode)   │ │
│  └────────────────────────────────────────────────────────────┘ │
│           ↓                                                      │
│  Output: AN-Encoded C Source File (encoded.c)                   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 技術スタック

- **言語**: Python 3.7以上
- **主要ライブラリ**:
  - `pycparser` (最新安定版): Cパーサーとコード生成器
  - 標準ライブラリ: `subprocess`, `os`, `sys`, `argparse`, `dataclasses`, `typing`
- **ツール**:
  - `cpp` (Cプリプロセッサ): マクロ展開とインクルード処理
  - GCC/Clang: 生成されたコードのコンパイルとテスト用

## 2. コンポーネント設計

### 2.1 コンポーネント一覧

| コンポーネント名       | 責務                                         | 依存関係                           |
| ---------------------- | -------------------------------------------- | ---------------------------------- |
| `Preprocessor`         | Cプリプロセッサの実行とファイル管理          | `subprocess`, `os`                 |
| `Parser`               | pycparserを使用したASTの生成                 | `pycparser.parse_file`             |
| `TypeConverter`        | 整数型の変換 (int→long long)                | `pycparser.c_ast`, `SymbolTable`   |
| `ValueEncoder`         | 定数と変数のエンコード                       | `pycparser.c_ast`, `SymbolTable`   |
| `OperationEncoder`     | 算術演算子の変換                             | `pycparser.c_ast`                  |
| `FunctionTransformer`  | ユーザー定義関数の変換                       | `TypeConverter`, `SymbolTable`     |
| `CheckInserter`        | デコード前のチェック挿入                     | `pycparser.c_ast`                  |
| `CodeGenerator`        | 変換後のASTからCコード生成                   | `pycparser.c_generator.CGenerator` |
| `HelperFunctionWriter` | ヘルパー関数のCコード生成                    | なし                               |
| `SymbolTable`          | 変数とその型情報の管理                       | `dataclasses`                      |
| `TransformerPipeline`  | 全変換ステップのオーケストレーション         | 全変換コンポーネント               |
| `CLI`                  | コマンドラインインターフェース               | `argparse`, `TransformerPipeline`  |

### 2.2 各コンポーネントの詳細

#### 2.2.1 Preprocessor

**目的**: Cプリプロセッサを実行し、pycparserが処理できる形式のCコードを生成する。

**公開インターフェース**:
```python
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

@dataclass
class PreprocessorConfig:
    """プリプロセッサの設定"""
    cpp_path: str = "cpp"  # Cプリプロセッサのパス
    cpp_args: list[str] = None  # 追加のプリプロセッサ引数
    fake_libc_include: Optional[Path] = None  # fake_libc_includeのパス

class Preprocessor:
    """Cプリプロセッサのラッパー"""

    def __init__(self, config: PreprocessorConfig):
        self.config = config

    def preprocess(self, input_file: Path, output_file: Path) -> bool:
        """
        Cソースファイルをプリプロセスする

        Args:
            input_file: 入力Cファイルのパス
            output_file: 出力ファイルのパス

        Returns:
            成功した場合True、失敗した場合False
        """
        pass
```

**内部実装方針**:
- `subprocess.run()` を使用して `cpp -E` を実行
- エラーハンドリング: プリプロセッサの失敗時は適切なエラーメッセージを表示
- 一時ファイル管理: `tempfile.NamedTemporaryFile` を使用

#### 2.2.2 Parser

**目的**: プリプロセス済みのCコードをASTに変換する。

**公開インターフェース**:
```python
from pycparser import c_ast
from pathlib import Path

class Parser:
    """pycparserを使用したCコードパーサー"""

    def __init__(self, fake_libc_include: Optional[Path] = None):
        self.fake_libc_include = fake_libc_include

    def parse(self, preprocessed_file: Path) -> c_ast.FileAST:
        """
        プリプロセス済みCファイルをパースしてASTを生成

        Args:
            preprocessed_file: プリプロセス済みファイルのパス

        Returns:
            pycparserのFileASTノード

        Raises:
            ParseError: パース失敗時
        """
        pass
```

**内部実装方針**:
- `pycparser.parse_file()` を使用
- `use_cpp=False` を指定 (すでにプリプロセス済み)
- fake_libc_includeのパスを設定

#### 2.2.3 SymbolTable

**目的**: 変数とその型情報を管理し、エンコード状態を追跡する。

**公開インターフェース**:
```python
from dataclasses import dataclass
from typing import Optional
from enum import Enum

class TypeKind(Enum):
    """C言語の型種別"""
    CHAR = "char"
    SHORT = "short"
    INT = "int"
    LONG = "long"
    LONG_LONG = "long long"
    UNSIGNED_LONG_LONG = "unsigned long long"

@dataclass
class SymbolInfo:
    """シンボル情報"""
    name: str
    original_type: TypeKind
    encoded_type: TypeKind
    is_encoded: bool = True
    is_function_param: bool = False

class SymbolTable:
    """変数と型情報の管理"""

    def __init__(self):
        self._symbols: dict[str, SymbolInfo] = {}
        self._scope_stack: list[set[str]] = [set()]  # スコープ管理

    def enter_scope(self) -> None:
        """新しいスコープに入る"""
        pass

    def exit_scope(self) -> None:
        """現在のスコープから出る"""
        pass

    def add_symbol(self, symbol: SymbolInfo) -> None:
        """シンボルを追加"""
        pass

    def get_symbol(self, name: str) -> Optional[SymbolInfo]:
        """シンボル情報を取得"""
        pass

    def is_encoded(self, name: str) -> bool:
        """変数がエンコードされているか確認"""
        pass
```

**内部実装方針**:
- 辞書を使用してシンボル名から情報へのマッピングを管理
- スコープスタックで変数のスコープを管理
- Phase 1では関数スコープのみサポート (ブロックスコープは将来の拡張)

#### 2.2.4 TypeConverter

**目的**: 整数型をエンコード後のサイズに対応する型に変換する。

**公開インターフェース**:
```python
from pycparser import c_ast

class TypeConverter(c_ast.NodeVisitor):
    """整数型の変換を行うASTビジター"""

    def __init__(self, symbol_table: SymbolTable):
        self.symbol_table = symbol_table

    def convert_type(self, type_node: c_ast.Node) -> c_ast.Node:
        """
        型ノードを変換する

        Args:
            type_node: 元の型ノード (TypeDecl, IdentifierType等)

        Returns:
            変換後の型ノード
        """
        pass

    def visit_Decl(self, node: c_ast.Decl) -> c_ast.Decl:
        """変数宣言ノードを訪問し、型を変換"""
        pass

    def visit_FuncDef(self, node: c_ast.FuncDef) -> c_ast.FuncDef:
        """関数定義ノードを訪問し、パラメータと戻り値の型を変換"""
        pass
```

**内部実装方針**:
- 型変換ルール:
  - `char` → `int` (符号なしの場合は `unsigned int`)
  - `short` → `int`
  - `int` → `long long` (符号なしの場合は `unsigned long long`)
  - `long` → `long long`
- ASTノードを直接書き換え (in-placeで変更)
- 変換した型情報をSymbolTableに登録

#### 2.2.5 ValueEncoder

**目的**: 定数と変数初期化式をエンコードする。

**公開インターフェース**:
```python
from pycparser import c_ast

class ValueEncoder(c_ast.NodeVisitor):
    """定数と変数のエンコードを行うASTビジター"""

    A = 58659  # エンコード定数

    def __init__(self, symbol_table: SymbolTable):
        self.symbol_table = symbol_table

    def visit_Constant(self, node: c_ast.Constant) -> c_ast.BinaryOp:
        """
        定数ノードを訪問し、エンコードされた値に変換

        Args:
            node: 定数ノード (例: Constant(type='int', value='5'))

        Returns:
            乗算ノード (例: BinaryOp(op='*', left=Constant('5'), right=Constant('58659')))
        """
        pass

    def visit_Decl(self, node: c_ast.Decl) -> c_ast.Decl:
        """変数宣言ノードを訪問し、初期化式をエンコード"""
        pass
```

**内部実装方針**:
- 定数値 `n` を `n * A` に変換
  - ASTノードとしては `BinaryOp(op='*', left=Constant(value='n'), right=Constant(value='58659'))` に変換
- 変数初期化式が定数の場合はエンコード
- 変数初期化式が変数の場合はそのまま (すでにエンコードされているため)

#### 2.2.6 OperationEncoder

**目的**: 算術演算子をエンコードされた値に対応する演算に変換する。

**公開インターフェース**:
```python
from pycparser import c_ast

class OperationEncoder(c_ast.NodeVisitor):
    """算術演算子の変換を行うASTビジター"""

    A = 58659  # エンコード定数

    def __init__(self, symbol_table: SymbolTable):
        self.symbol_table = symbol_table

    def visit_BinaryOp(self, node: c_ast.BinaryOp) -> c_ast.Node:
        """
        二項演算ノードを訪問し、エンコード対応の演算に変換

        Args:
            node: 二項演算ノード

        Returns:
            変換後のノード

        変換ルール:
            - +, - : そのまま (コードワードを保持)
            - * : (m_enc * n_enc) / A
            - / : (m_enc * A) / n_enc
            - % : (m_enc % n_enc) (要確認)
        """
        pass

    def visit_UnaryOp(self, node: c_ast.UnaryOp) -> c_ast.Node:
        """単項演算ノードを訪問 (Phase 1では変更なし)"""
        pass
```

**内部実装方針**:
- 乗算の変換: `m * n` → `(m_enc * n_enc) / A`
  - AST: `BinaryOp(op='/', left=BinaryOp(op='*', ...), right=Constant('58659'))`
- 除算の変換: `m / n` → `(m_enc * A) / n_enc`
  - AST: `BinaryOp(op='/', left=BinaryOp(op='*', left=m_enc, right=Constant('58659')), right=n_enc)`
- 加算・減算はそのまま
- 比較演算 (`==`, `!=`, `<`, `>`, `<=`, `>=`) もそのまま (エンコードされた値同士の比較として機能)

#### 2.2.7 FunctionTransformer

**目的**: ユーザー定義関数のパラメータと戻り値の型を変換する。

**公開インターフェース**:
```python
from pycparser import c_ast

class FunctionTransformer(c_ast.NodeVisitor):
    """ユーザー定義関数の変換を行うASTビジター"""

    def __init__(self, symbol_table: SymbolTable, type_converter: TypeConverter):
        self.symbol_table = symbol_table
        self.type_converter = type_converter

    def visit_FuncDef(self, node: c_ast.FuncDef) -> c_ast.FuncDef:
        """
        関数定義ノードを訪問し、変換する

        変換内容:
            - パラメータの型を変換 (int → long long)
            - 戻り値の型を変換
            - 関数内部の変数をシンボルテーブルに登録
        """
        pass
```

**内部実装方針**:
- `TypeConverter` を使用してパラメータと戻り値の型を変換
- 関数パラメータをシンボルテーブルに登録 (is_function_param=True)
- Phase 1では外部関数の処理は対象外 (Phase 2で実装)

#### 2.2.8 CheckInserter

**目的**: デコード前にチェックを挿入する。

**公開インターフェース**:
```python
from pycparser import c_ast

class CheckInserter(c_ast.NodeVisitor):
    """デコード前のチェック挿入を行うASTビジター"""

    A = 58659  # エンコード定数

    def __init__(self, symbol_table: SymbolTable):
        self.symbol_table = symbol_table

    def create_check(self, var_name: str) -> c_ast.FuncCall:
        """
        チェック用の関数呼び出しノードを作成

        Args:
            var_name: チェック対象の変数名

        Returns:
            an_assert(var_name % A == 0) の関数呼び出しノード
        """
        pass

    def visit_Assignment(self, node: c_ast.Assignment) -> list[c_ast.Node]:
        """
        代入ノードを訪問
        Phase 1では特別な処理なし (Phase 2でstore前のチェックを追加)
        """
        pass
```

**内部実装方針**:
- Phase 1では最小限のチェックのみ実装
- チェック関数呼び出し: `an_assert(v_enc % A == 0)`
- Phase 2以降でload/store直後のチェックを追加

#### 2.2.9 CodeGenerator

**目的**: 変換後のASTからCコードを生成する。

**公開インターフェース**:
```python
from pycparser import c_ast
from pycparser.c_generator import CGenerator as PycparserCGenerator

class CodeGenerator:
    """変換後のASTからCコード生成"""

    def __init__(self):
        self.generator = PycparserCGenerator()

    def generate(self, ast: c_ast.FileAST, include_helpers: bool = True) -> str:
        """
        ASTからCコードを生成

        Args:
            ast: 変換後のFileAST
            include_helpers: ヘルパー関数を含めるか

        Returns:
            生成されたCコード
        """
        pass
```

**内部実装方針**:
- `pycparser.c_generator.CGenerator` を使用
- ヘルパー関数を先頭に追加
- インデントとフォーマットは `CGenerator` に任せる

#### 2.2.10 HelperFunctionWriter

**目的**: エラーチェック用のヘルパー関数のCコードを生成する。

**公開インターフェース**:
```python
class HelperFunctionWriter:
    """ヘルパー関数のCコード生成"""

    A = 58659  # エンコード定数

    @staticmethod
    def get_helper_functions() -> str:
        """
        ヘルパー関数のCコードを返す

        Returns:
            ヘルパー関数の定義 (an_assert, decode, encode等)
        """
        pass
```

**内部実装方針**:
- 以下のヘルパー関数を定義:
  ```c
  #include <stdio.h>
  #include <stdlib.h>

  #define A 58659

  // エラーチェック用アサーション
  static inline void an_assert(int condition) {
      if (!condition) {
          fprintf(stderr, "AN-encoding error detected!\n");
          abort();
      }
  }

  // デコード操作 (Phase 1では使用頻度低い)
  static inline long long an_decode(unsigned long long v_enc) {
      an_assert(v_enc % A == 0);
      return v_enc / A;
  }

  // エンコード操作 (Phase 1では使用頻度低い)
  static inline unsigned long long an_encode(long long v) {
      return v * A;
  }
  ```

#### 2.2.11 TransformerPipeline

**目的**: 全変換ステップを統合し、順序を管理する。

**公開インターフェース**:
```python
from pathlib import Path
from dataclasses import dataclass

@dataclass
class TransformConfig:
    """変換の設定"""
    encoding_constant: int = 58659
    enable_checks: bool = True
    preprocessor_config: PreprocessorConfig = None

class TransformerPipeline:
    """AN-encoding変換パイプライン"""

    def __init__(self, config: TransformConfig):
        self.config = config
        self.symbol_table = SymbolTable()

        # 各変換コンポーネントの初期化
        self.preprocessor = Preprocessor(config.preprocessor_config)
        self.parser = Parser()
        self.type_converter = TypeConverter(self.symbol_table)
        self.value_encoder = ValueEncoder(self.symbol_table)
        self.operation_encoder = OperationEncoder(self.symbol_table)
        self.function_transformer = FunctionTransformer(
            self.symbol_table, self.type_converter
        )
        self.check_inserter = CheckInserter(self.symbol_table)
        self.code_generator = CodeGenerator()

    def transform(self, input_file: Path, output_file: Path) -> bool:
        """
        Cソースファイルを変換

        Args:
            input_file: 入力Cファイルのパス
            output_file: 出力ファイルのパス

        Returns:
            成功した場合True
        """
        # 1. Preprocess
        # 2. Parse
        # 3. Transform AST (順序重要)
        #    3.1 FunctionTransformer (関数のスキャンとシンボルテーブル構築)
        #    3.2 TypeConverter (型変換)
        #    3.3 ValueEncoder (定数と変数のエンコード)
        #    3.4 OperationEncoder (演算子の変換)
        #    3.5 CheckInserter (チェック挿入)
        # 4. Generate code
        pass
```

**内部実装方針**:
- 各ステップをメソッドとして実装
- エラーハンドリング: 各ステップで失敗時は適切なエラーメッセージを表示
- ログ出力: 各ステップの開始・終了をログに記録 (オプション)

#### 2.2.12 CLI

**目的**: コマンドラインインターフェースを提供する。

**公開インターフェース**:
```python
import argparse

class CLI:
    """コマンドラインインターフェース"""

    def __init__(self):
        self.parser = self._create_parser()

    def _create_parser(self) -> argparse.ArgumentParser:
        """引数パーサーを作成"""
        pass

    def run(self, args: list[str] = None) -> int:
        """
        CLIを実行

        Args:
            args: コマンドライン引数 (Noneの場合はsys.argvを使用)

        Returns:
            終了コード (0: 成功, 1以上: エラー)
        """
        pass
```

**内部実装方針**:
- `argparse` を使用
- 引数:
  - `input_file`: 入力Cファイルのパス (必須)
  - `-o, --output`: 出力ファイルのパス (デフォルト: `{input_file}_encoded.c`)
  - `--encoding-constant`: エンコード定数A (デフォルト: 58659)
  - `--no-checks`: チェック挿入を無効化 (デバッグ用)
  - `--cpp-path`: Cプリプロセッサのパス (デフォルト: `cpp`)
  - `-v, --verbose`: 詳細ログ出力

## 3. データフロー

### 3.1 データフロー図

```
Input C Source (original.c)
    ↓
[Preprocessor]
    ↓
Preprocessed C Source (temp.i)
    ↓
[Parser (pycparser)]
    ↓
Original AST (c_ast.FileAST)
    ↓
[FunctionTransformer] → SymbolTable (関数とパラメータ)
    ↓
[TypeConverter] → Modified AST (型変換済み)
    ↓
[ValueEncoder] → Modified AST (定数エンコード済み)
    ↓
[OperationEncoder] → Modified AST (演算子変換済み)
    ↓
[CheckInserter] → Modified AST (チェック挿入済み)
    ↓
Transformed AST
    ↓
[CodeGenerator]
    ↓
Helper Functions (C code) + Transformed C Code
    ↓
Output C Source (encoded.c)
```

### 3.2 データ変換

#### 入力データ形式
標準的なC言語ソースコード:
```c
int add(int a, int b) {
    return a + b;
}

int main() {
    int x = 5;
    int y = 3;
    int z = add(x, y);
    return 0;
}
```

#### 処理過程

**ステップ1: プリプロセス**
- マクロ展開、インクルード処理後のCコード

**ステップ2: AST生成**
```
FileAST:
  FuncDef: add
    Decl: a (type: int)
    Decl: b (type: int)
    Compound:
      Return:
        BinaryOp: +
          ID: a
          ID: b
  FuncDef: main
    Compound:
      Decl: x (init: Constant: 5)
      Decl: y (init: Constant: 3)
      Decl: z (init: FuncCall: add(x, y))
      Return: Constant: 0
```

**ステップ3: AST変換**

3.1 型変換後:
- `int a` → `long long a`
- `int b` → `long long b`
- `int x` → `long long x`

3.2 値エンコード後:
- `Constant: 5` → `BinaryOp: * (Constant: 5, Constant: 58659)`
- `Constant: 3` → `BinaryOp: * (Constant: 3, Constant: 58659)`

3.3 演算子変換後:
- `a + b` → `a + b` (そのまま)

#### 出力データ形式
AN-encodingされたCコード:
```c
#include <stdio.h>
#include <stdlib.h>

#define A 58659

static inline void an_assert(int condition) {
    if (!condition) {
        fprintf(stderr, "AN-encoding error detected!\n");
        abort();
    }
}

long long add(long long a, long long b) {
    return a + b;
}

long long main() {
    long long x = 5 * 58659;
    long long y = 3 * 58659;
    long long z = add(x, y);
    return 0;
}
```

## 4. APIインターフェース

### 4.1 内部API

モジュール間のインターフェースは各コンポーネントの公開インターフェースで定義済み。

### 4.2 外部API

Phase 1では外部APIは提供しない。コマンドラインツールとしてのみ使用。

## 5. エラーハンドリング

### 5.1 エラー分類

| エラータイプ             | 発生箇所            | 対処方法                                     |
| ------------------------ | ------------------- | -------------------------------------------- |
| プリプロセスエラー       | Preprocessor        | エラーメッセージ表示、終了コード1で終了      |
| パースエラー             | Parser              | ファイル名と行番号を表示、終了コード2で終了  |
| 型変換エラー             | TypeConverter       | 警告を表示、可能な範囲で処理継続             |
| サポート外の構文         | 各Transformer       | 警告を表示、該当ノードはスキップ             |
| ファイルI/Oエラー        | 全コンポーネント    | エラーメッセージ表示、終了コード3で終了      |
| 実行時エラー (生成コード) | 生成されたCコード内 | `an_assert` でアボート、エラーメッセージ出力 |

### 5.2 エラー通知

- **コンパイル時エラー** (変換時):
  - 標準エラー出力 (stderr) にメッセージを出力
  - エラーレベル: ERROR, WARNING, INFO
  - フォーマット: `[ERROR] Preprocessor: Failed to run cpp command`

- **実行時エラー** (生成されたコード):
  - `an_assert` 関数がエラーを検出
  - `stderr` にメッセージを出力: `"AN-encoding error detected!"`
  - `abort()` でプログラムを終了

## 6. セキュリティ設計

### 6.1 認証・認可

該当なし (ローカルツール)

### 6.2 データ保護

- 入力Cファイルに悪意のあるコードが含まれる可能性を考慮
  - プリプロセッサの実行時に `subprocess` のセキュリティベストプラクティスに従う
  - シェルインジェクション対策: `shell=False` を使用
- 一時ファイルのセキュリティ
  - `tempfile.NamedTemporaryFile` を使用し、適切な権限 (0o600) を設定

## 7. テスト設計

**詳細なテスト設計については、`/test-design`コマンドを実行してテスト設計書を作成してください。**

テスト設計書では以下の内容を定義します:

- **正常系テストケース**:
  - 単純な算術演算プログラム
  - ユーザー定義関数を含むプログラム
  - 複数の変数と定数を含むプログラム

- **異常系テストケース**:
  - サポート外の構文 (ポインタ、配列、ビット演算など)
  - プリプロセスエラー
  - パースエラー

- **境界値テストケース**:
  - 最大値・最小値の定数
  - 型の境界 (char, short, int, long long)

- **パフォーマンステスト**:
  - 中規模プログラム (数千行) の変換時間測定

- **自動化戦略**:
  - pytest を使用したユニットテスト
  - 統合テスト (入力C → 出力C → コンパイル → 実行)

## 8. パフォーマンス最適化

### 8.1 想定される負荷

- 入力ファイルサイズ: 数KB〜数百KB (中規模プログラム)
- 変換時間目標: 1000行のプログラムを1秒以内

### 8.2 最適化方針

Phase 1では最適化は優先度低。基本実装に注力。

- **実装時の注意点**:
  - AST走査は最小限に抑える (可能な限り1パスで処理)
  - 不要なノードのコピーを避ける (in-placeで変更)

- **将来の最適化** (Phase 3):
  - Accumulationベースのチェック
  - 不要なチェックの削除

## 9. デプロイメント

### 9.1 デプロイ構成

Phase 1ではローカル開発環境でのみ使用。

- **インストール方法**:
  ```bash
  cd /Users/aoikida/Desktop/encoding
  python -m pip install -e .
  ```

- **実行方法**:
  ```bash
  an-transformer input.c -o output.c
  ```

### 9.2 設定管理

- 環境変数: なし
- 設定ファイル: なし (将来的に `.an-transformer.yaml` などを検討)
- コマンドライン引数で全設定を指定

## 10. 実装上の注意事項

### 10.1 pycparserのAST構造

- **重要なノードタイプ** (Phase 1で使用):
  - `FileAST`: ファイル全体のルートノード
  - `FuncDef`: 関数定義
  - `Decl`: 変数宣言
  - `TypeDecl`: 型宣言
  - `IdentifierType`: 型名 (int, long longなど)
  - `Constant`: 定数
  - `BinaryOp`: 二項演算
  - `UnaryOp`: 単項演算
  - `Assignment`: 代入
  - `FuncCall`: 関数呼び出し
  - `ID`: 識別子 (変数名)
  - `Compound`: 複合文 (ブロック)
  - `Return`: return文

- **AST変換のベストプラクティス**:
  - `NodeVisitor` パターンを使用
  - `visit_NodeType` メソッドをオーバーライド
  - 子ノードを訪問する場合は `self.generic_visit(node)` を呼び出す
  - ノードを置き換える場合は新しいノードを返す

### 10.2 型変換の注意点

- **符号の扱い**:
  - エンコードされた値は `unsigned long long` として扱う
  - 元の値が `signed` の場合、変換後も符号を保持するか検討が必要
  - Phase 1では符号付き整数のみサポート (符号なし整数は将来の拡張)

- **型情報の取得**:
  - `IdentifierType` ノードの `names` 属性から型名を取得
  - 複数の修飾子がある場合があるため注意 (例: `['unsigned', 'long', 'long']`)

### 10.3 演算子変換の注意点

- **除算のゼロ除算チェック**:
  - Phase 1では実装しない
  - Phase 2以降でゼロ除算チェックを追加することを検討

- **剰余演算 `%` の扱い**:
  - `(m_enc % n_enc)` はコードワードを保持しない可能性がある
  - Phase 1では剰余演算の変換は未定義 (警告を表示してスキップ)

### 10.4 関数の扱い

- **main関数の戻り値**:
  - Phase 1では `main` の戻り値も `long long` に変換
  - OSが期待する戻り値 (0-255) との不整合に注意
  - 将来的に `main` の戻り値はデコードして返すことを検討

### 10.5 実装順序の推奨

1. **HelperFunctionWriter**: 最初に実装 (依存なし)
2. **SymbolTable**: 次に実装 (他のコンポーネントが依存)
3. **Preprocessor, Parser**: 基本的な入出力処理
4. **TypeConverter**: 型変換ロジック
5. **ValueEncoder**: 定数と変数のエンコード
6. **OperationEncoder**: 演算子の変換
7. **FunctionTransformer**: 関数の変換
8. **CheckInserter**: チェック挿入 (Phase 1では最小限)
9. **CodeGenerator**: コード生成
10. **TransformerPipeline**: パイプライン統合
11. **CLI**: コマンドラインインターフェース

### 10.6 テスト駆動開発の推奨

- 各コンポーネントを実装する前にユニットテストを作成
- 小さなASTフラグメントでテストし、段階的に複雑なケースに対応
- 実際のCコードをパースして変換し、コンパイル可能か確認

### 10.7 デバッグ支援

- **AST可視化**:
  - `ast.show()` メソッドでASTを表示
  - 変換前後のASTを比較してデバッグ

- **中間コード出力**:
  - 各変換ステップ後のCコードを出力するオプションを提供
  - `--dump-ast`: AST をダンプ
  - `--dump-intermediate`: 各ステップの中間コードを出力

## 11. Phase 1完了基準

Phase 1 (MVP) の完了基準:

- [ ] プリプロセッサが正常に動作する
- [ ] パーサーがプリプロセス済みCコードをASTに変換できる
- [ ] 整数型 (`char`, `short`, `int`) が `long long` に変換される
- [ ] 整数定数が `n * A` にエンコードされる
- [ ] 変数初期化式がエンコードされる
- [ ] 加算・減算演算がそのまま保持される
- [ ] 乗算が `(m_enc * n_enc) / A` に変換される
- [ ] 除算が `(m_enc * A) / n_enc` に変換される
- [ ] 比較演算がそのまま保持される
- [ ] ユーザー定義関数のパラメータと戻り値の型が変換される
- [ ] ヘルパー関数 (`an_assert`) が出力コードに含まれる
- [ ] 変換後のコードがコンパイル可能である
- [ ] 以下のテストケースが成功する:
  - [ ] 単純な加算プログラム (`int a = 5; int b = 3; int c = a + b;`)
  - [ ] 乗算・除算を含むプログラム
  - [ ] ユーザー定義関数を含むプログラム (`int add(int a, int b) { return a + b; }`)
  - [ ] 比較演算を含むプログラム (`if (a > b) { ... }`)

## 12. Phase 2以降への拡張ポイント

Phase 1の設計では、以下の拡張ポイントを考慮:

- **SymbolTable**: ポインタ型と配列型の情報を格納できる構造
- **CheckInserter**: load/store直後のチェックを挿入する仕組み
- **FunctionTransformer**: 外部関数の識別とラッパー生成
- **OperationEncoder**: ビット演算のデコード→演算→エンコード変換

これらの機能はPhase 2で実装予定。
