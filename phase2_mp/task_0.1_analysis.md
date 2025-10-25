# Task 0.1: 既存コード調査と依存関係分析

**作成日**: 2025-10-25
**ステータス**: 完了

## 概要

Phase 1コードベースの詳細な調査を実施し、Phase 2実装の基盤となる情報を整理しました。

---

## 1. プロジェクト構造

### ディレクトリ構成

```
/Users/aoikida/Desktop/encoding/
├── src/an_transformer/          # メインパッケージ
│   ├── __init__.py             # バージョン情報 (v0.1.0)
│   ├── pipeline.py             # 変換パイプライン全体のオーケストレーション
│   ├── symbol_table.py         # シンボルテーブル (変数・型情報管理)
│   ├── preprocessor.py         # Cプリプロセッサラッパー
│   ├── parser.py               # pycparserラッパー
│   ├── type_converter.py       # 型変換 (int → long long)
│   ├── value_encoder.py        # 値エンコード (n → n * A)
│   ├── operation_encoder.py    # 演算エンコード (*, / の変換)
│   ├── check_inserter.py       # エラーチェック挿入
│   ├── code_generator.py       # C コード生成
│   ├── helper_functions.py     # ヘルパー関数生成
│   ├── cli.py                  # コマンドラインインターフェース
│   └── __main__.py             # エントリポイント
├── tests/                       # テストスイート (133個のテスト)
│   ├── test_symbol_table.py
│   ├── test_type_converter.py
│   ├── test_value_encoder.py
│   ├── test_operation_encoder.py
│   ├── test_check_inserter.py
│   ├── test_pipeline.py
│   └── integration/             # 統合テスト
│       ├── test_simple_addition.py
│       ├── test_arithmetic.py
│       ├── test_comparison.py
│       └── test_function.py
├── examples/                    # サンプルCプログラム
│   ├── test_simple.c
│   ├── test_arithmetic.c
│   ├── test_comparison.c
│   ├── test_function.c
│   └── *_encoded.c             # 変換後の出力
├── pycparser/                   # pycparserライブラリ (ローカルコピー)
└── .tmp/                        # Phase 2設計ドキュメント
    ├── requirements.md
    ├── design.md
    ├── test_design.md
    └── tasks.md
```

---

## 2. AST変換パイプライン (Phase 1)

### パイプライン全体のフロー

`TransformerPipeline` ([pipeline.py:39-157](src/an_transformer/pipeline.py#L39-L157)) が全体を統括:

```
入力Cファイル
    ↓
[1] Preprocessor (前処理)
    ↓
[2] Parser (AST生成)
    ↓
[3] AST Transformation (以下の順序で実行)
    │
    ├─→ 1. TypeConverter (型変換: int → long long)
    ├─→ 2. ValueEncoder (値エンコード: n → n * A)
    ├─→ 3. OperationEncoder (演算エンコード: *, /)
    └─→ 4. CheckInserter (チェック挿入: Phase 1では最小限)
    ↓
[4] CodeGenerator (コード生成 + ヘルパー関数追加)
    ↓
出力Cファイル
```

**重要**: 変換の順序は固定であり、Phase 2でもこの順序を維持する必要があります。

### AST変換の順序が重要な理由

1. **TypeConverter** が先: エンコード前に型を拡張 (int → long long)
2. **ValueEncoder** が次: 定数を `n * A` に変換
3. **OperationEncoder** がその後: 演算を AN-encoding 対応に変換
4. **CheckInserter** が最後: 必要な箇所にチェックを挿入

---

## 3. 主要コンポーネント詳細分析

### 3.1 SymbolTable ([symbol_table.py](src/an_transformer/symbol_table.py))

**役割**: 変数と型情報の管理

**現在の実装**:

```python
@dataclass
class SymbolInfo:
    name: str                           # 変数名
    original_type: TypeKind             # 元の型 (int, char, etc.)
    encoded_type: TypeKind              # エンコード後の型 (long long)
    is_encoded: bool = True             # エンコードされているか
    is_function_param: bool = False     # 関数パラメータか

class SymbolTable:
    def __init__(self):
        self._symbols: dict[str, SymbolInfo] = {}
        self._scope_stack: list[set[str]] = [set()]  # スコープ管理

    def enter_scope(self) -> None: ...
    def exit_scope(self) -> None: ...
    def add_symbol(self, symbol: SymbolInfo) -> None: ...
    def get_symbol(self, name: str) -> Optional[SymbolInfo]: ...
    def is_encoded(self, name: str) -> bool: ...
```

**Phase 2での拡張が必要なフィールド** (Task 0.2で実装):

```python
# ポインタ情報
is_pointer: bool = False
pointer_level: int = 0                  # Phase 2では0または1のみ
pointed_type: Optional[str] = None
pointed_encoded_type: Optional[str] = None

# 配列情報
is_array: bool = False
array_dimensions: Optional[List[int]] = None
element_type: Optional[str] = None
element_encoded_type: Optional[str] = None
```

**アーキテクチャの評価**:
- ✅ スコープ管理が実装済み (関数・ブロック対応)
- ✅ データクラスベースで拡張しやすい設計
- ✅ Phase 2の要件に対応可能な構造

---

### 3.2 TypeConverter ([type_converter.py](src/an_transformer/type_converter.py))

**役割**: 整数型を大きな型に変換 (AN-encodingを格納するため)

**変換ルール**:

```python
TYPE_CONVERSION = {
    'char': 'int',
    'short': 'int',
    'int': 'long long',
    'long': 'long long',
    'unsigned int': 'unsigned long long',
    # ... (全17パターン)
}
```

**処理対象**:
- `visit_Decl`: 変数宣言の型変換
- `visit_FuncDef`: 関数の戻り値型とパラメータ型の変換

**Phase 2での拡張が必要な処理**:
- ポインタ型の変換 (`int *` → `long long *`)
- 配列要素型の変換 (`int arr[10]` → `long long arr[10]`)
- ポインタレベルの検出と記録

**現在の制限**:
- ポインタ・配列は未対応 (Phase 2で実装)

---

### 3.3 ValueEncoder ([value_encoder.py](src/an_transformer/value_encoder.py))

**役割**: 定数と初期化式をエンコード (`n` → `n * A`)

**エンコード定数**: `A = 58659`

**主要メソッド**:

```python
def encode_constant(self, value: str) -> c_ast.BinaryOp:
    """n を n * A に変換"""
    const_node = c_ast.Constant(type='int', value=value)
    a_node = c_ast.ID(name='A')  # マクロ定義として使用
    return c_ast.BinaryOp(op='*', left=const_node, right=a_node)
```

**処理対象**:
- `visit_Constant`: すべての整数定数
- `visit_Decl`: 変数初期化式
- `visit_Assignment`: 代入の右辺
- `visit_Return`: return文の値 (ただし `return 0` は除外)

**Phase 2での注意点**:
- 配列インデックスはエンコードしない (要実装)
- ポインタ値自体はエンコードしない (要実装)

---

### 3.4 OperationEncoder ([operation_encoder.py](src/an_transformer/operation_encoder.py))

**役割**: 演算をAN-encoding対応に変換

**変換ルール**:

| 演算 | 変換 |
|------|------|
| `a + b` | `a_enc + b_enc` (変換不要) |
| `a - b` | `a_enc - b_enc` (変換不要) |
| `a * b` | `(a_enc * b_enc) / A` |
| `a / b` | `(a_enc * A) / b_enc` |
| `a == b` | `a_enc == b_enc` (変換不要) |
| `a < b` | `a_enc < b_enc` (変換不要) |

**実装の特徴**:
- `visit_BinaryOp`: 再帰的に子ノードを処理してから変換
- `n * A` 形式のエンコード定数は変換しない (無限ループ防止)

**Phase 2での拡張**:
- ビット演算 (`&`, `|`, `^`, `~`, `<<`, `>>`) の対応
  - パターン: `a & b` → `an_encode(an_decode(a) & an_decode(b))`

---

### 3.5 CheckInserter ([check_inserter.py](src/an_transformer/check_inserter.py))

**役割**: ランタイムチェックの挿入

**Phase 1の実装状況**:
- チェック生成メソッドのみ実装
- 実際のチェック挿入は最小限 (将来の拡張用)

**主要メソッド**:

```python
def create_check(self, var_name: str) -> c_ast.FuncCall:
    """an_assert(var_name % A == 0) を生成"""
    ...

def create_check_expr(self, expr: c_ast.Node) -> c_ast.FuncCall:
    """an_assert(expr % A == 0) を生成"""
    ...
```

**Phase 2で実装が必要な機能**:
- ポインタデリファレンス前後のチェック (`*p` 読み書き)
- 配列アクセス前後のチェック (`arr[i]` 読み書き)
- 外部関数呼び出し前のデコードチェック

**アーキテクチャの評価**:
- ✅ チェック生成ロジックは既に実装済み
- ✅ Phase 2では `visit_*` メソッドを拡張してチェック挿入

---

### 3.6 HelperFunctions & CodeGenerator

**HelperFunctionWriter** ([helper_functions.py](src/an_transformer/helper_functions.py)):

```c
#define A 58659

static inline void an_assert(int condition) {
    if (!condition) {
        fprintf(stderr, "AN-encoding error detected!\n");
        abort();
    }
}

static inline long long an_decode(unsigned long long v_enc) {
    an_assert(v_enc % A == 0);
    return v_enc / A;
}

static inline unsigned long long an_encode(long long v) {
    return v * A;
}
```

**注意**:
- `an_decode()` と `an_encode()` は既に定義済み
- Phase 2のビット演算で直接使用可能

**CodeGenerator** ([code_generator.py](src/an_transformer/code_generator.py)):
- pycparserの `CGenerator` をラップ
- ヘルパー関数を先頭に自動挿入
- シンプルで拡張不要

---

## 4. 依存関係マップ

### コンポーネント間の依存関係

```
TransformerPipeline (統括)
    │
    ├─→ Preprocessor (独立)
    ├─→ Parser (独立)
    ├─→ SymbolTable ──┐
    │                 │
    ├─→ TypeConverter ────→ SymbolTable (read/write)
    ├─→ ValueEncoder ─────→ SymbolTable (read)
    ├─→ OperationEncoder ─→ SymbolTable (read)
    ├─→ CheckInserter ────→ SymbolTable (read)
    │
    └─→ CodeGenerator
            └─→ HelperFunctionWriter (独立)
```

**重要な依存関係**:

1. **SymbolTable は最初に初期化**
   - すべての Visitor がこれに依存
   - Phase 2での拡張は最優先

2. **TypeConverter が最初に実行**
   - SymbolTable に型情報を登録
   - 後続の Visitor がこの情報を参照

3. **変換順序の依存**:
   ```
   TypeConverter → ValueEncoder → OperationEncoder → CheckInserter
   ```

---

## 5. Phase 2で影響を受けるコンポーネント

### 変更が必要なファイル (優先度順)

#### 🔴 必須 (Major Changes)

1. **symbol_table.py** (Task 0.2)
   - `SymbolInfo` にポインタ・配列フィールドを追加
   - `register_pointer()`, `register_array()` メソッドを追加

2. **type_converter.py** (Task 1.2, 2.2)
   - `visit_PtrDecl()` を実装 (ポインタ型変換)
   - `visit_ArrayDecl()` を実装 (配列型変換)

3. **check_inserter.py** (Task 1.3, 2.3)
   - `visit_UnaryOp()` を拡張 (デリファレンス検出: `*p`)
   - `visit_ArrayRef()` を実装 (配列アクセス検出: `arr[i]`)

4. **value_encoder.py** (Task 1.2, 2.2)
   - 配列初期化リストのエンコード
   - 配列インデックス除外ロジック
   - ポインタ値除外ロジック

#### 🟡 新規作成 (New Components)

5. **pointer_handler.py** (Task 1.1) - NEW
   - `PointerHandler` クラス
   - ポインタ宣言の検出と SymbolTable 登録

6. **array_handler.py** (Task 2.1) - NEW
   - `ArrayHandler` クラス
   - 配列宣言の検出と SymbolTable 登録

7. **bitwise_handler.py** (Task 3.1) - NEW
   - `BitwiseHandler` クラス
   - ビット演算の検出と decode/encode 挿入

8. **external_func_classifier.py** (Task 4.1) - NEW
   - `ExternalFuncClassifier` クラス
   - 関数呼び出しの分類 (Safe/Unsafe/Unknown)

9. **external_func_handler.py** (Task 4.3) - NEW
   - `ExternalFuncHandler` クラス
   - 外部関数呼び出しの引数デコード処理

10. **config/external_functions.yaml** (Task 4.2) - NEW
    - 外部関数のホワイトリスト

#### 🟢 軽微な変更 (Minor Changes)

11. **pipeline.py** (各ステージで更新)
    - `_transform_ast()` メソッドに新規ハンドラを追加
    - 変換順序の更新

12. **helper_functions.py** (変更不要)
    - ✅ `an_decode()`, `an_encode()` は既に実装済み

---

## 6. 変更影響範囲の分析

### Phase 1 との後方互換性

**絶対条件**: Phase 1 の既存テスト (133個) がすべてパスすること

**リスク箇所**:

1. **SymbolTable 拡張**
   - フィールド追加のみ (既存フィールドは変更しない)
   - 既存の `add_symbol()` は互換性を維持

2. **TypeConverter 拡張**
   - 新規 `visit_PtrDecl()`, `visit_ArrayDecl()` を追加
   - 既存の `visit_Decl()`, `visit_FuncDef()` は変更しない

3. **ValueEncoder**
   - 配列・ポインタの除外ロジックを追加
   - 既存の定数エンコードロジックは維持

4. **CheckInserter**
   - 新規処理を追加するのみ
   - Phase 1では空実装だったメソッドを具体化

**互換性維持のベストプラクティス**:
- 各ステージ完了後に Phase 1 テスト (133個) を実行
- 失敗した場合は即座に修正
- 新規機能は既存機能に影響しないよう分離

---

## 7. テスト体制

### 現在のテスト構成 (Phase 1)

```bash
$ pytest tests --collect-only
============================= test session starts ==============================
collected 133 items
```

**内訳**:
- ユニットテスト: ~120個
  - `test_symbol_table.py`: SymbolTable のテスト
  - `test_type_converter.py`: 型変換のテスト
  - `test_value_encoder.py`: 値エンコードのテスト
  - `test_operation_encoder.py`: 演算変換のテスト
  - `test_check_inserter.py`: チェック生成のテスト
  - `test_pipeline.py`: パイプライン全体のテスト

- 統合テスト: ~13個
  - `integration/test_simple_addition.py`
  - `integration/test_arithmetic.py`
  - `integration/test_comparison.py`
  - `integration/test_function.py`

**テストの実行**:
```bash
pytest tests/                        # 全テスト実行
pytest tests/test_symbol_table.py   # 個別実行
pytest --cov=an_transformer         # カバレッジ測定
```

### Phase 2 テストディレクトリ構造 (Task 0.3で作成)

```
tests/
├── unit/
│   └── phase2/              # NEW
│       ├── test_pointer_handler.py (23個)
│       ├── test_array_handler.py (26個)
│       ├── test_bitwise_handler.py (20個)
│       └── test_external_func.py (17個)
└── integration/
    └── phase2/              # NEW
        ├── test_pointer_integration.py (5個)
        ├── test_array_integration.py (5個)
        ├── test_bitwise_integration.py (3個)
        ├── test_external_func_integration.py (5個)
        └── test_phase2_comprehensive.py (5個)
```

**Phase 2 目標テスト数**: 150+ (Phase 1: 133 + Phase 2: 150 = 283個)

---

## 8. 技術的負債と既知の問題

### Phase 1 の制限事項

1. **未対応の機能**:
   - ポインタと配列 → Phase 2で実装
   - ビット演算 → Phase 2で実装
   - 外部関数呼び出し → Phase 2で実装
   - 構造体 → Phase 3以降
   - 関数ポインタ → Phase 3以降

2. **チェック挿入の不完全性**:
   - Phase 1ではチェック挿入が最小限
   - Phase 2でポインタ・配列のload/storeチェックを追加

3. **エラー検出能力**:
   - Phase 1では基本的なエラー検出のみ
   - Phase 2で網羅的なチェックを実装

### コード品質

- ✅ 型ヒントあり (Python 3.7+)
- ✅ ドキュメンテーション充実
- ✅ テストカバレッジ良好 (133テスト)
- ✅ モジュール分割が適切
- ⚠️ 一部のVisitorで `generic_visit()` と手動訪問が混在

---

## 9. Phase 2 実装の推奨戦略

### リファクタリング計画

#### 優先度 1: SymbolTable 拡張 (Task 0.2)
- **目的**: すべての Phase 2 機能の基盤
- **作業**: フィールド追加、メソッド追加
- **リスク**: 低 (additive change)

#### 優先度 2: テストインフラ整備 (Task 0.3)
- **目的**: Phase 2 テストの効率的な実行
- **作業**: ディレクトリ作成、ヘルパー関数作成
- **リスク**: なし (新規作成)

#### 優先度 3: 段階的実装 (Stage 1-4)
- **Stage 1**: ポインタ (2-3週間)
- **Stage 2**: 配列 (2-3週間)
- **Stage 3**: ビット演算 (1-2週間)
- **Stage 4**: 外部関数 (1-2週間)

各ステージ完了時に Phase 1 テスト (133個) を実行して後方互換性を確認。

---

## 10. リスク評価と対策

### 高リスク項目

| リスク | 影響 | 確率 | 対策 |
|--------|------|------|------|
| SymbolTable拡張でPhase 1が壊れる | 🔴 High | 🟡 Medium | フィールド追加のみ、既存ロジックは変更しない |
| ポインタ検出ロジックの複雑性 | 🟡 Medium | 🟡 Medium | pycparser ASTの事前調査、段階的実装 |
| 配列多次元対応の複雑性 | 🟡 Medium | 🟡 Medium | 1次元配列を先に完成、その後拡張 |
| AST変換順序の誤り | 🔴 High | 🟢 Low | 既存の順序を維持、新規ハンドラは適切な位置に挿入 |
| Phase 1回帰テスト失敗 | 🔴 High | 🟡 Medium | 各ステージでテスト実行、早期発見 |

### 中リスク項目

| リスク | 影響 | 確率 | 対策 |
|--------|------|------|------|
| ビット演算の網羅性不足 | 🟡 Medium | 🟡 Medium | 演算子ごとにテストケース作成 |
| 外部関数ホワイトリストの不完全性 | 🟡 Medium | 🟢 Low | 保守的なデフォルト動作 (Unknown → Unsafe) |
| フォーマット文字列解析の複雑性 | 🟢 Low | 🟡 Medium | 正規表現で対応、複雑なケースは保留 |

---

## 11. 完了条件チェックリスト

- [x] `src/an_transformer/` 配下の全モジュールをレビュー
- [x] AST変換パイプラインの処理順序を確認
- [x] `SymbolTable` の現在の実装を詳細分析
- [x] `TypeConverter` のロジックを理解
- [x] Phase 2で影響を受けるコンポーネントをリストアップ

### 成果物

- [x] 既存コンポーネントの依存関係図が作成されている
- [x] Phase 2で変更が必要な箇所がリストアップされている
- [x] リファクタリング計画が立案されている

---

## 12. 次のステップ

**次タスク**: Task 0.2 - SymbolTable拡張

**推奨開始時期**: 即座に開始可能

**準備事項**:
- このドキュメントの内容を確認
- `.tmp/design.md` のSymbolTable設計を参照
- Phase 1テストが現在すべてパスすることを確認

---

## 補足資料

### 参考ファイル

- [Design Document](.tmp/design.md) - Phase 2の詳細設計
- [Requirements Document](.tmp/requirements.md) - Phase 2の要件定義
- [Test Design Document](.tmp/test_design.md) - Phase 2のテスト設計
- [Task List](.tmp/tasks.md) - Phase 2の実装タスクリスト

### エンコーディング定数

```c
#define A 58659  // Configuration A from paper
```

**エラー検出確率**: p_sdc = 0.007 (99.3%のシングルビットフリップを検出)

---

**分析完了日**: 2025-10-25
**次回更新**: Task 0.2完了時
