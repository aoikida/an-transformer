# Phase 2 実装タスクリスト

## 概要

このドキュメントは、Phase 2 (ポインタ・配列・ビット演算・外部関数対応) の実装を管理可能なタスクに分解したものです。

**目標**: 282+ テストを達成 (Phase 1: 132 + Phase 2: 150+)
**期間**: 8-12週間
**アプローチ**: 段階的実装、各ステージで動作確認

---

## タスク階層

```
Stage 0: 準備・リファクタリング (1週間)
  ├── Task 0.1: 既存コード調査
  ├── Task 0.2: SymbolTable拡張
  └── Task 0.3: テストインフラ整備

Stage 1: ポインタ保護 (2-3週間)
  ├── Task 1.1: PointerHandler実装
  ├── Task 1.2: ポインタ型変換
  ├── Task 1.3: デリファレンスチェック挿入
  ├── Task 1.4: ポインタユニットテスト (23個)
  └── Task 1.5: ポインタ統合テスト (5個)

Stage 2: 配列サポート (2-3週間)
  ├── Task 2.1: ArrayHandler実装
  ├── Task 2.2: 配列要素型変換
  ├── Task 2.3: 配列アクセスチェック
  ├── Task 2.4: 配列ユニットテスト (26個)
  └── Task 2.5: 配列統合テスト (5個)

Stage 3: ビット演算 (1-2週間)
  ├── Task 3.1: BitwiseHandler実装
  ├── Task 3.2: デコード・エンコード挿入
  ├── Task 3.3: ビット演算ユニットテスト (20個)
  └── Task 3.4: ビット演算統合テスト (3個)

Stage 4: 外部関数 (1-2週間)
  ├── Task 4.1: ExternalFuncClassifier実装
  ├── Task 4.2: ホワイトリスト整備
  ├── Task 4.3: ラッパー生成
  ├── Task 4.4: 外部関数ユニットテスト (17個)
  └── Task 4.5: 外部関数統合テスト (5個)

Stage 5: 統合・文書化 (1-2週間)
  ├── Task 5.1: Phase 1回帰テスト (132個)
  ├── Task 5.2: Phase 2統合テスト (5個)
  ├── Task 5.3: パフォーマンステスト
  ├── Task 5.4: エラー検出テスト
  └── Task 5.5: 文書更新
```

---

## Stage 0: 準備・リファクタリング (1週間)

### Task 0.1: 既存コード調査と依存関係分析

**目的**: Phase 1コードベースの理解と変更影響範囲の特定

**作業内容**:
- [ ] `src/an_transformer/`配下の全モジュールをレビュー
- [ ] AST変換パイプラインの処理順序を確認
- [ ] `SymbolTable`の現在の実装を詳細分析
- [ ] `TypeConverter`のロジックを理解
- [ ] Phase 2で影響を受けるコンポーネントをリストアップ

**完了条件**:
- 既存コンポーネントの依存関係図が作成されている
- Phase 2で変更が必要な箇所がリストアップされている
- リファクタリング計画が立案されている

**見積時間**: 4-8時間
**依存関係**: なし

---

### Task 0.2: SymbolTable拡張

**目的**: ポインタ・配列情報を管理できるよう`SymbolTable`を拡張

**作業内容**:
- [ ] `SymbolInfo`データクラスに以下のフィールドを追加:
  ```python
  is_pointer: bool = False
  pointer_level: int = 0
  pointed_type: Optional[str] = None
  pointed_encoded_type: Optional[str] = None

  is_array: bool = False
  array_dimensions: Optional[List[int]] = None
  element_type: Optional[str] = None
  element_encoded_type: Optional[str] = None
  ```
- [ ] ポインタ登録メソッド `register_pointer()` を追加
- [ ] 配列登録メソッド `register_array()` を追加
- [ ] 既存の`register_variable()`と統合
- [ ] SymbolTable用のユニットテスト (12個) を実装

**完了条件**:
- `tests/unit/test_symbol_table.py` に12個のテストケースが追加されている
- すべてのテストがパスする
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 6-10時間
**依存関係**: Task 0.1

**ファイル**:
- `src/an_transformer/symbol_table.py`
- `tests/unit/test_symbol_table.py`

---

### Task 0.3: テストインフラ整備

**目的**: Phase 2のテストを効率的に実行できるインフラを構築

**作業内容**:
- [ ] `tests/unit/phase2/` ディレクトリを作成
- [ ] `tests/integration/phase2/` ディレクトリを作成
- [ ] テストヘルパー関数を追加:
  - `compile_and_run_test()`: コンパイル・実行・検証を一括実行
  - `assert_transformation()`: 変換結果の検証
  - `inject_bit_flip()`: エラー注入テスト用
- [ ] Phase 2専用のテストフィクスチャを作成
- [ ] CI設定を更新 (Phase 2テストを追加)

**完了条件**:
- テストディレクトリ構造が整備されている
- テストヘルパー関数が実装されている
- ダミーテストを1つ追加し、CI上で実行できることを確認

**見積時間**: 4-6時間
**依存関係**: なし

**ファイル**:
- `tests/unit/phase2/__init__.py`
- `tests/integration/phase2/__init__.py`
- `tests/helpers.py` (新規作成)

---

## Stage 1: ポインタ保護 (2-3週間)

### Task 1.1: PointerHandler実装 (コア機能)

**目的**: ポインタ宣言を検出し、SymbolTableに登録するビジターを実装

**作業内容**:
- [ ] `src/an_transformer/pointer_handler.py` を新規作成
- [ ] `PointerHandler` クラスを実装:
  ```python
  class PointerHandler(c_ast.NodeVisitor):
      def __init__(self, symbol_table: SymbolTable):
          self.symbol_table = symbol_table

      def visit_Decl(self, node):
          # ポインタ宣言の検出
          pass

      def visit_PtrDecl(self, node):
          # ポインタ型情報の抽出
          pass
  ```
- [ ] ポインタレベル (1レベルのみ) を検出
- [ ] pointed_typeとpointed_encoded_typeを推論
- [ ] SymbolTableに登録

**完了条件**:
- 以下のコードを正しく処理できる:
  ```c
  int x = 10;
  int *p = &x;
  long long y_enc = 20 * AN_A;
  long long *q = &y_enc;
  ```
- SymbolTableに `is_pointer=True`, `pointer_level=1` で登録される

**見積時間**: 8-12時間
**依存関係**: Task 0.2

**ファイル**:
- `src/an_transformer/pointer_handler.py` (新規)

---

### Task 1.2: ポインタ型変換

**目的**: ポインタの指す型を`long long`に変換

**作業内容**:
- [ ] `TypeConverter`を拡張してポインタ型に対応
- [ ] ポインタ宣言の型変換ロジックを実装:
  ```c
  // Before
  int *p;

  // After
  long long *p;  // pointed-to type is expanded
  ```
- [ ] SymbolTableのpointed_encoded_typeを更新
- [ ] ポインタ初期化式の型整合性を確保

**完了条件**:
- 以下の変換が正しく行われる:
  ```c
  // Input
  int x = 5;
  int *p = &x;

  // Output
  long long x = 5 * AN_A;
  long long *p = &x;
  ```
- TypeConverter用のテスト (12個中ポインタ関連4個) がパスする

**見積時間**: 6-10時間
**依存関係**: Task 1.1

**ファイル**:
- `src/an_transformer/type_converter.py`
- `tests/unit/test_type_converter.py`

---

### Task 1.3: デリファレンスチェック挿入

**目的**: ポインタデリファレンス時にAN-Encodingチェックを挿入

**作業内容**:
- [ ] `CheckInserter`を拡張してポインタload/store操作を検出
- [ ] デリファレンス読み取り時のチェック挿入:
  ```c
  // Before
  long long y = *p;

  // After
  an_assert(*p % AN_A == 0);
  long long y = *p;
  ```
- [ ] デリファレンス書き込み時のチェック挿入:
  ```c
  // Before
  *p = x + y;

  // After
  *p = x + y;
  an_assert(*p % AN_A == 0);
  ```
- [ ] 複数デリファレンス (`**p` は Phase 2ではサポート外) のエラー処理

**完了条件**:
- load/store操作の前後に適切なチェックが挿入される
- 以下のコードが正しく変換される:
  ```c
  int x = 10, *p = &x;
  int y = *p;      // load check
  *p = 20;         // store check
  ```

**見積時間**: 10-14時間
**依存関係**: Task 1.2

**ファイル**:
- `src/an_transformer/check_inserter.py`

---

### Task 1.4: ポインタユニットテスト (23個)

**目的**: ポインタ機能の網羅的なユニットテストを実装

**作業内容**:
- [ ] `tests/unit/phase2/test_pointer_handler.py` を作成
- [ ] 以下のカテゴリで23個のテストケースを実装:
  - **基本ポインタ宣言** (3個):
    - `test_pointer_declaration_to_int`
    - `test_pointer_declaration_to_encoded_var`
    - `test_null_pointer_initialization`
  - **デリファレンス操作** (5個):
    - `test_pointer_dereference_read`
    - `test_pointer_dereference_write`
    - `test_pointer_arithmetic_simple`
    - `test_address_of_operator`
    - `test_pointer_to_pointer_assignment`
  - **型変換** (4個):
    - `test_pointer_type_conversion`
    - `test_pointer_to_different_types`
    - `test_const_pointer`
    - `test_pointer_cast`
  - **チェック挿入** (6個):
    - `test_load_check_insertion`
    - `test_store_check_insertion`
    - `test_multiple_dereferences`
    - `test_dereference_in_expression`
    - `test_dereference_in_condition`
    - `test_dereference_in_loop`
  - **エッジケース** (5個):
    - `test_pointer_in_struct` (Phase 2では未対応エラー)
    - `test_function_pointer` (Phase 2では未対応エラー)
    - `test_pointer_to_pointer` (Phase 2では未対応エラー)
    - `test_void_pointer` (Phase 2では未対応エラー)
    - `test_pointer_array` (配列との組み合わせ)

**完了条件**:
- 23個のテストケースがすべて実装されている
- すべてのテストがパスする
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 12-16時間
**依存関係**: Task 1.3

**ファイル**:
- `tests/unit/phase2/test_pointer_handler.py` (新規)

---

### Task 1.5: ポインタ統合テスト (5個)

**目的**: 実際のCプログラムでポインタ機能をE2Eテスト

**作業内容**:
- [ ] `tests/integration/phase2/test_pointer_integration.py` を作成
- [ ] 以下の5個の統合テストを実装:
  1. **swap関数テスト**:
     ```c
     void swap(int *a, int *b) {
         int temp = *a;
         *a = *b;
         *b = temp;
     }
     int main() {
         int x = 5, y = 10;
         swap(&x, &y);
         return 0;
     }
     ```
  2. **配列とポインタの組み合わせ**:
     ```c
     int main() {
         int arr[5] = {1, 2, 3, 4, 5};
         int *p = arr;
         int sum = 0;
         for (int i = 0; i < 5; i++) {
             sum += *(p + i);
         }
         return 0;
     }
     ```
  3. **ポインタ経由の計算**:
     ```c
     int main() {
         int a = 10, b = 20;
         int *pa = &a, *pb = &b;
         int result = (*pa) + (*pb);
         return 0;
     }
     ```
  4. **動的メモリ風操作** (スタック上):
     ```c
     int main() {
         int buffer[100];
         int *ptr = buffer;
         *ptr = 42;
         return 0;
     }
     ```
  5. **エラー注入テスト** (ビットフリップ検出):
     ```c
     int main() {
         int x = 100;
         int *p = &x;
         // Inject bit flip in *p
         *p ^= 1;  // Should trigger an_assert
         return 0;
     }
     ```

**完了条件**:
- 5個の統合テストがすべて実装されている
- テスト1-4はコンパイル・実行成功
- テスト5はエラーコード142で終了することを確認
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 10-14時間
**依存関係**: Task 1.4

**ファイル**:
- `tests/integration/phase2/test_pointer_integration.py` (新規)
- `examples/phase2/pointer_*.c` (テスト用サンプルコード)

---

## Stage 2: 配列サポート (2-3週間)

### Task 2.1: ArrayHandler実装 (コア機能)

**目的**: 配列宣言を検出し、SymbolTableに登録するビジターを実装

**作業内容**:
- [ ] `src/an_transformer/array_handler.py` を新規作成
- [ ] `ArrayHandler` クラスを実装:
  ```python
  class ArrayHandler(c_ast.NodeVisitor):
      def __init__(self, symbol_table: SymbolTable):
          self.symbol_table = symbol_table

      def visit_ArrayDecl(self, node):
          # 配列宣言の検出
          pass

      def _extract_dimensions(self, node):
          # 多次元配列の次元情報抽出
          pass
  ```
- [ ] 1次元・多次元配列の次元情報を抽出
- [ ] 配列要素型とエンコード後の型を推論
- [ ] SymbolTableに登録

**完了条件**:
- 以下のコードを正しく処理できる:
  ```c
  int arr1[10];
  int arr2[3][4];
  int arr3[2][3][4];
  ```
- SymbolTableに `is_array=True`, `array_dimensions=[10]` などが登録される

**見積時間**: 8-12時間
**依存関係**: Task 0.2

**ファイル**:
- `src/an_transformer/array_handler.py` (新規)

---

### Task 2.2: 配列要素型変換

**目的**: 配列要素型を`long long`に変換

**作業内容**:
- [ ] `TypeConverter`を拡張して配列型に対応
- [ ] 配列宣言の型変換ロジックを実装:
  ```c
  // Before
  int arr[10];

  // After
  long long arr[10];  // element type is expanded
  ```
- [ ] 多次元配列の型変換:
  ```c
  // Before
  int matrix[3][4];

  // After
  long long matrix[3][4];
  ```
- [ ] SymbolTableのelement_encoded_typeを更新
- [ ] 配列初期化式の型整合性を確保

**完了条件**:
- 以下の変換が正しく行われる:
  ```c
  // Input
  int arr[5] = {1, 2, 3, 4, 5};

  // Output
  long long arr[5] = {1 * AN_A, 2 * AN_A, 3 * AN_A, 4 * AN_A, 5 * AN_A};
  ```
- TypeConverter用のテスト (12個中配列関連4個) がパスする

**見積時間**: 8-12時間
**依存関係**: Task 2.1

**ファイル**:
- `src/an_transformer/type_converter.py`
- `tests/unit/test_type_converter.py`

---

### Task 2.3: 配列アクセスチェック挿入

**目的**: 配列要素アクセス時にAN-Encodingチェックを挿入

**作業内容**:
- [ ] `CheckInserter`を拡張して配列アクセスを検出
- [ ] 配列読み取り時のチェック挿入:
  ```c
  // Before
  long long y = arr[i];

  // After
  an_assert(arr[i] % AN_A == 0);
  long long y = arr[i];
  ```
- [ ] 配列書き込み時のチェック挿入:
  ```c
  // Before
  arr[i] = x + y;

  // After
  arr[i] = x + y;
  an_assert(arr[i] % AN_A == 0);
  ```
- [ ] 多次元配列アクセスへの対応 (`arr[i][j]`)
- [ ] 配列インデックスはエンコードしない (Phase 2仕様)

**完了条件**:
- 配列アクセスの前後に適切なチェックが挿入される
- インデックス式 `i`, `j` はエンコードされない
- 以下のコードが正しく変換される:
  ```c
  int arr[10];
  arr[5] = 42;         // store check
  int x = arr[5];      // load check
  ```

**見積時間**: 10-14時間
**依存関係**: Task 2.2

**ファイル**:
- `src/an_transformer/check_inserter.py`

---

### Task 2.4: 配列ユニットテスト (26個)

**目的**: 配列機能の網羅的なユニットテストを実装

**作業内容**:
- [ ] `tests/unit/phase2/test_array_handler.py` を作成
- [ ] 以下のカテゴリで26個のテストケースを実装:
  - **基本配列宣言** (5個):
    - `test_1d_array_declaration`
    - `test_2d_array_declaration`
    - `test_3d_array_declaration`
    - `test_array_initialization`
    - `test_array_zero_initialization`
  - **配列アクセス** (6個):
    - `test_array_read_access`
    - `test_array_write_access`
    - `test_array_index_expression`
    - `test_array_access_in_loop`
    - `test_multidimensional_access`
    - `test_array_pointer_equivalence`
  - **型変換** (4個):
    - `test_array_element_type_conversion`
    - `test_multidimensional_type_conversion`
    - `test_array_initialization_encoding`
    - `test_array_const`
  - **チェック挿入** (6個):
    - `test_array_load_check`
    - `test_array_store_check`
    - `test_multidimensional_load_check`
    - `test_multidimensional_store_check`
    - `test_array_access_in_expression`
    - `test_array_access_in_condition`
  - **インデックス処理** (5個):
    - `test_index_not_encoded`
    - `test_variable_index`
    - `test_expression_index`
    - `test_index_bounds` (境界チェックなし - C仕様通り)
    - `test_negative_index` (未定義動作 - 検出しない)

**完了条件**:
- 26個のテストケースがすべて実装されている
- すべてのテストがパスする
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 12-18時間
**依存関係**: Task 2.3

**ファイル**:
- `tests/unit/phase2/test_array_handler.py` (新規)

---

### Task 2.5: 配列統合テスト (5個)

**目的**: 実際のCプログラムで配列機能をE2Eテスト

**作業内容**:
- [ ] `tests/integration/phase2/test_array_integration.py` を作成
- [ ] 以下の5個の統合テストを実装:
  1. **バブルソートテスト**:
     ```c
     void bubble_sort(int arr[], int n) {
         for (int i = 0; i < n-1; i++) {
             for (int j = 0; j < n-i-1; j++) {
                 if (arr[j] > arr[j+1]) {
                     int temp = arr[j];
                     arr[j] = arr[j+1];
                     arr[j+1] = temp;
                 }
             }
         }
     }
     int main() {
         int arr[5] = {64, 34, 25, 12, 22};
         bubble_sort(arr, 5);
         return 0;
     }
     ```
  2. **行列演算テスト**:
     ```c
     int main() {
         int A[2][3] = {{1, 2, 3}, {4, 5, 6}};
         int B[2][3] = {{7, 8, 9}, {10, 11, 12}};
         int C[2][3];
         for (int i = 0; i < 2; i++) {
             for (int j = 0; j < 3; j++) {
                 C[i][j] = A[i][j] + B[i][j];
             }
         }
         return 0;
     }
     ```
  3. **配列累積和**:
     ```c
     int main() {
         int arr[10] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10};
         int sum = 0;
         for (int i = 0; i < 10; i++) {
             sum += arr[i];
         }
         return 0;
     }
     ```
  4. **3次元配列操作**:
     ```c
     int main() {
         int tensor[2][3][4];
         for (int i = 0; i < 2; i++) {
             for (int j = 0; j < 3; j++) {
                 for (int k = 0; k < 4; k++) {
                     tensor[i][j][k] = i + j + k;
                 }
             }
         }
         return 0;
     }
     ```
  5. **エラー注入テスト** (配列要素破損検出):
     ```c
     int main() {
         int arr[5] = {10, 20, 30, 40, 50};
         // Inject bit flip in arr[2]
         arr[2] ^= 1;
         int x = arr[2];  // Should trigger an_assert
         return 0;
     }
     ```

**完了条件**:
- 5個の統合テストがすべて実装されている
- テスト1-4はコンパイル・実行成功
- テスト5はエラーコード142で終了することを確認
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 10-14時間
**依存関係**: Task 2.4

**ファイル**:
- `tests/integration/phase2/test_array_integration.py` (新規)
- `examples/phase2/array_*.c` (テスト用サンプルコード)

---

## Stage 3: ビット演算 (1-2週間)

### Task 3.1: BitwiseHandler実装 (コア機能)

**目的**: ビット演算を検出し、デコード・エンコード処理を挿入

**作業内容**:
- [ ] `src/an_transformer/bitwise_handler.py` を新規作成
- [ ] `BitwiseHandler` クラスを実装:
  ```python
  class BitwiseHandler(c_ast.NodeVisitor):
      def __init__(self, symbol_table: SymbolTable):
          self.symbol_table = symbol_table

      def visit_BinaryOp(self, node):
          # ビット演算子を検出
          pass

      def visit_UnaryOp(self, node):
          # ビット反転を検出
          pass
  ```
- [ ] 対象ビット演算子:
  - `&` (AND)
  - `|` (OR)
  - `^` (XOR)
  - `~` (NOT)
  - `<<` (左シフト)
  - `>>` (右シフト)
- [ ] 変換パターン:
  ```c
  // Before
  int c = a & b;

  // After
  long long c = an_encode(an_decode(a) & an_decode(b));
  ```

**完了条件**:
- 6種類のビット演算すべてに対応
- 以下のコードが正しく変換される:
  ```c
  int a = 0xFF, b = 0xF0;
  int c = a & b;
  int d = a | b;
  int e = a ^ b;
  int f = ~a;
  int g = a << 2;
  int h = a >> 2;
  ```

**見積時間**: 8-12時間
**依存関係**: Task 0.2

**ファイル**:
- `src/an_transformer/bitwise_handler.py` (新規)

---

### Task 3.2: ヘルパー関数の統合

**目的**: `an_decode()` と `an_encode()` ヘルパー関数を生成コードに含める

**作業内容**:
- [ ] `HelperGenerator` モジュールを拡張 (または新規作成)
- [ ] 既存の `an_assert()` に加えて以下を生成:
  ```c
  static inline long long an_encode(long long x) {
      return x * AN_A;
  }

  static inline long long an_decode(long long x_enc) {
      an_assert(x_enc % AN_A == 0);
      return x_enc / AN_A;
  }
  ```
- [ ] 出力コードの先頭に自動挿入
- [ ] 重複定義を防ぐガード処理

**完了条件**:
- ビット演算を含むコードを変換時、ヘルパー関数が自動生成される
- 以下のコードが正しくコンパイル・実行される:
  ```c
  int main() {
      int a = 5;
      int b = a << 1;  // Uses an_decode/an_encode
      return 0;
  }
  ```

**見積時間**: 4-6時間
**依存関係**: Task 3.1

**ファイル**:
- `src/an_transformer/helper_generator.py` (新規または拡張)

---

### Task 3.3: ビット演算ユニットテスト (20個)

**目的**: ビット演算機能の網羅的なユニットテストを実装

**作業内容**:
- [ ] `tests/unit/phase2/test_bitwise_handler.py` を作成
- [ ] 以下のカテゴリで20個のテストケースを実装:
  - **基本ビット演算** (6個):
    - `test_bitwise_and`
    - `test_bitwise_or`
    - `test_bitwise_xor`
    - `test_bitwise_not`
    - `test_left_shift`
    - `test_right_shift`
  - **複合演算** (4個):
    - `test_combined_bitwise_ops`
    - `test_bitwise_in_expression`
    - `test_nested_bitwise_ops`
    - `test_bitwise_with_constants`
  - **代入演算** (6個):
    - `test_and_assign` (`&=`)
    - `test_or_assign` (`|=`)
    - `test_xor_assign` (`^=`)
    - `test_left_shift_assign` (`<<=`)
    - `test_right_shift_assign` (`>>=`)
    - `test_compound_assign_in_loop`
  - **デコード・エンコード** (4個):
    - `test_decode_insertion`
    - `test_encode_insertion`
    - `test_helper_function_generation`
    - `test_multiple_bitwise_in_statement`

**完了条件**:
- 20個のテストケースがすべて実装されている
- すべてのテストがパスする
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 10-14時間
**依存関係**: Task 3.2

**ファイル**:
- `tests/unit/phase2/test_bitwise_handler.py` (新規)

---

### Task 3.4: ビット演算統合テスト (3個)

**目的**: 実際のCプログラムでビット演算機能をE2Eテスト

**作業内容**:
- [ ] `tests/integration/phase2/test_bitwise_integration.py` を作成
- [ ] 以下の3個の統合テストを実装:
  1. **ビットマスク操作**:
     ```c
     int main() {
         int flags = 0;
         flags |= 0x01;   // Set bit 0
         flags |= 0x04;   // Set bit 2
         int has_bit_0 = flags & 0x01;
         int has_bit_1 = flags & 0x02;
         flags &= ~0x01;  // Clear bit 0
         return 0;
     }
     ```
  2. **ビットシフト計算**:
     ```c
     int main() {
         int x = 5;
         int doubled = x << 1;    // x * 2
         int quadrupled = x << 2; // x * 4
         int halved = x >> 1;     // x / 2
         return 0;
     }
     ```
  3. **XORスワップ** (エラー注入含む):
     ```c
     int main() {
         int a = 10, b = 20;
         a ^= b;
         b ^= a;
         a ^= b;
         // Now a=20, b=10
         // Inject bit flip in a
         a ^= 0x100;  // Should trigger an_assert on next use
         int c = a + 0;
         return 0;
     }
     ```

**完了条件**:
- 3個の統合テストがすべて実装されている
- テスト1-2はコンパイル・実行成功
- テスト3はエラーコード142で終了することを確認
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 6-10時間
**依存関係**: Task 3.3

**ファイル**:
- `tests/integration/phase2/test_bitwise_integration.py` (新規)
- `examples/phase2/bitwise_*.c` (テスト用サンプルコード)

---

## Stage 4: 外部関数 (1-2週間)

### Task 4.1: ExternalFuncClassifier実装 (コア機能)

**目的**: 関数呼び出しを検出し、外部関数かどうかを分類

**作業内容**:
- [ ] `src/an_transformer/external_func_classifier.py` を新規作成
- [ ] `ExternalFuncClassifier` クラスを実装:
  ```python
  class ExternalFuncClassifier:
      def __init__(self, symbol_table: SymbolTable):
          self.symbol_table = symbol_table
          self.whitelist = self._load_whitelist()

      def is_external(self, func_name: str) -> bool:
          pass

      def classify_call(self, node) -> FunctionCallType:
          pass
  ```
- [ ] 関数呼び出しサイトを検出 (`visit_FuncCall`)
- [ ] SymbolTableを参照して関数の定義有無を確認
- [ ] 外部関数を3つに分類:
  - **Safe**: エンコード値をそのまま渡せる (例: `abs()`)
  - **Unsafe**: デコードが必要 (例: `printf()`)
  - **Unknown**: ホワイトリストにない (保守的にUnsafe扱い)

**完了条件**:
- 以下のコードで関数を正しく分類できる:
  ```c
  int main() {
      int x = 10;
      printf("%d\n", x);  // Unsafe
      int y = abs(x);     // Safe
      custom_func(x);     // Unknown (user-defined)
      return 0;
  }
  ```

**見積時間**: 8-12時間
**依存関係**: Task 0.2

**ファイル**:
- `src/an_transformer/external_func_classifier.py` (新規)

---

### Task 4.2: ホワイトリスト整備

**目的**: 標準ライブラリ関数のホワイトリストを作成

**作業内容**:
- [ ] `config/external_functions.yaml` を作成
- [ ] 以下のカテゴリで関数を分類:
  ```yaml
  safe_functions:
    - abs
    - labs
    - fabs
    - sqrt  # Needs encoding-aware wrapper
    - ceil
    - floor

  unsafe_functions:
    - printf
    - scanf
    - fprintf
    - sprintf
    - sscanf
    - malloc
    - free
    - memcpy
    - strcmp

  # Phase 2では未対応
  unsupported_functions:
    - longjmp
    - setjmp
  ```
- [ ] ホワイトリストローダーを実装
- [ ] 設定ファイルのバリデーション

**完了条件**:
- `external_functions.yaml` に20個以上の関数が登録されている
- ExternalFuncClassifierがYAMLを正しく読み込める
- 分類ロジックが正しく動作する

**見積時間**: 4-6時間
**依存関係**: Task 4.1

**ファイル**:
- `config/external_functions.yaml` (新規)
- `src/an_transformer/config_loader.py` (新規)

---

### Task 4.3: ラッパー生成とデコード挿入

**目的**: Unsafe関数呼び出し時に引数をデコードする処理を挿入

**作業内容**:
- [ ] `ExternalFuncHandler` を実装
- [ ] Unsafe関数呼び出しの引数を変換:
  ```c
  // Before
  printf("%d\n", x);

  // After
  printf("%lld\n", an_decode(x));
  ```
- [ ] Safe関数はそのまま通す:
  ```c
  // Before
  int y = abs(x);

  // After (no change)
  long long y = abs(x);  // abs() works with encoded values
  ```
- [ ] Unknown関数は警告を出して保守的に処理:
  ```c
  // Before
  custom_func(x);

  // After (conservative: decode)
  custom_func(an_decode(x));  // Warning issued
  ```
- [ ] フォーマット文字列の自動変換 (`%d` → `%lld`)

**完了条件**:
- 以下のコードが正しく変換される:
  ```c
  int x = 10;
  printf("Value: %d\n", x);  // → printf("Value: %lld\n", an_decode(x));
  int y = abs(x);            // → long long y = abs(x);
  ```
- フォーマット文字列が自動変換される

**見積時間**: 10-14時間
**依存関係**: Task 4.2

**ファイル**:
- `src/an_transformer/external_func_handler.py` (新規)

---

### Task 4.4: 外部関数ユニットテスト (17個)

**目的**: 外部関数機能の網羅的なユニットテストを実装

**作業内容**:
- [ ] `tests/unit/phase2/test_external_func.py` を作成
- [ ] 以下のカテゴリで17個のテストケースを実装:
  - **関数分類** (5個):
    - `test_classify_safe_function`
    - `test_classify_unsafe_function`
    - `test_classify_unknown_function`
    - `test_whitelist_loading`
    - `test_user_defined_function`
  - **引数変換** (6個):
    - `test_decode_unsafe_args`
    - `test_preserve_safe_args`
    - `test_multiple_arguments`
    - `test_mixed_safe_unsafe_args`
    - `test_constant_arguments`
    - `test_expression_arguments`
  - **フォーマット文字列** (4個):
    - `test_printf_format_conversion`
    - `test_scanf_format_conversion`
    - `test_sprintf_format_conversion`
    - `test_multiple_format_specifiers`
  - **エッジケース** (2個):
    - `test_variadic_function`
    - `test_function_pointer_call` (Phase 2では未対応エラー)

**完了条件**:
- 17個のテストケースがすべて実装されている
- すべてのテストがパスする
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 10-14時間
**依存関係**: Task 4.3

**ファイル**:
- `tests/unit/phase2/test_external_func.py` (新規)

---

### Task 4.5: 外部関数統合テスト (5個)

**目的**: 実際のCプログラムで外部関数機能をE2Eテスト

**作業内容**:
- [ ] `tests/integration/phase2/test_external_func_integration.py` を作成
- [ ] 以下の5個の統合テストを実装:
  1. **printfテスト**:
     ```c
     #include <stdio.h>
     int main() {
         int x = 42;
         int y = 100;
         printf("x=%d, y=%d\n", x, y);
         return 0;
     }
     ```
  2. **absテスト**:
     ```c
     #include <stdlib.h>
     int main() {
         int x = -10;
         int y = abs(x);
         printf("abs(%d) = %d\n", x, y);
         return 0;
     }
     ```
  3. **数学関数テスト**:
     ```c
     #include <math.h>
     int main() {
         int x = 16;
         int y = (int)sqrt(x);
         printf("sqrt(%d) = %d\n", x, y);
         return 0;
     }
     ```
  4. **複合テスト** (複数の外部関数):
     ```c
     #include <stdio.h>
     #include <stdlib.h>
     int main() {
         int arr[5] = {-3, 7, -1, 4, -9};
         for (int i = 0; i < 5; i++) {
             printf("arr[%d] = %d, abs = %d\n", i, arr[i], abs(arr[i]));
         }
         return 0;
     }
     ```
  5. **エラー検出テスト** (外部関数経由):
     ```c
     int main() {
         int x = 100;
         x ^= 1;  // Inject bit flip
         printf("%d\n", x);  // an_decode should trigger error
         return 0;
     }
     ```

**完了条件**:
- 5個の統合テストがすべて実装されている
- テスト1-4はコンパイル・実行成功し、期待される出力が得られる
- テスト5はエラーコード142で終了することを確認
- Phase 1の既存テスト (132個) がすべてパスする

**見積時間**: 10-14時間
**依存関係**: Task 4.4

**ファイル**:
- `tests/integration/phase2/test_external_func_integration.py` (新規)
- `examples/phase2/external_*.c` (テスト用サンプルコード)

---

## Stage 5: 統合・文書化 (1-2週間)

### Task 5.1: Phase 1回帰テスト

**目的**: Phase 2の実装がPhase 1の機能を破壊していないことを確認

**作業内容**:
- [ ] Phase 1の既存テスト (132個) をすべて実行
- [ ] 失敗したテストを調査・修正
- [ ] AST変換パイプラインの順序を再確認
- [ ] Phase 1とPhase 2の機能が干渉していないかチェック

**完了条件**:
- Phase 1の132個のテストがすべてパスする
- テストカバレッジが90%以上を維持
- Phase 1の既存サンプルコードが正しく変換される

**見積時間**: 6-10時間
**依存関係**: Task 1.5, 2.5, 3.4, 4.5

**ファイル**:
- `tests/unit/test_*.py` (Phase 1)
- `tests/integration/test_*.py` (Phase 1)

---

### Task 5.2: Phase 2統合テスト

**目的**: Phase 2の全機能を組み合わせた複合テストを実施

**作業内容**:
- [ ] `tests/integration/phase2/test_phase2_comprehensive.py` を作成
- [ ] 以下の5個の複合統合テストを実装:
  1. **ポインタ + 配列 + 外部関数**:
     ```c
     #include <stdio.h>
     void print_array(int *arr, int n) {
         for (int i = 0; i < n; i++) {
             printf("%d ", arr[i]);
         }
         printf("\n");
     }
     int main() {
         int arr[5] = {1, 2, 3, 4, 5};
         print_array(arr, 5);
         return 0;
     }
     ```
  2. **配列 + ビット演算**:
     ```c
     int main() {
         int flags[10];
         for (int i = 0; i < 10; i++) {
             flags[i] = 1 << i;  // Set bit i
         }
         int combined = 0;
         for (int i = 0; i < 10; i++) {
             combined |= flags[i];
         }
         return 0;
     }
     ```
  3. **ポインタ + ビット演算 + 外部関数**:
     ```c
     #include <stdio.h>
     int main() {
         int x = 0xFF;
         int *p = &x;
         int masked = (*p) & 0xF0;
         printf("Masked: %d\n", masked);
         return 0;
     }
     ```
  4. **すべての機能を含む複雑なプログラム**:
     ```c
     #include <stdio.h>
     #include <stdlib.h>

     void process_data(int *data, int n) {
         for (int i = 0; i < n; i++) {
             data[i] = abs(data[i]);
             data[i] &= 0xFFFF;  // Mask to 16 bits
         }
     }

     int main() {
         int data[10] = {-1, -2, 3, -4, 5, -6, 7, -8, 9, -10};
         process_data(data, 10);

         int sum = 0;
         for (int i = 0; i < 10; i++) {
             sum += data[i];
             printf("%d ", data[i]);
         }
         printf("\nSum: %d\n", sum);

         return 0;
     }
     ```
  5. **エラー注入総合テスト**:
     ```c
     int main() {
         int arr[5] = {10, 20, 30, 40, 50};
         int *p = &arr[2];

         // Inject bit flip
         *p ^= 0x100;

         // Should trigger error on any of these
         int x = *p;         // Load check
         arr[2] = arr[2];    // Store check
         printf("%d\n", *p); // Decode check

         return 0;
     }
     ```

**完了条件**:
- 5個の複合統合テストがすべて実装されている
- テスト1-4はコンパイル・実行成功
- テスト5はエラーコード142で終了することを確認
- すべてのPhase 2機能が正しく連携している

**見積時間**: 12-16時間
**依存関係**: Task 5.1

**ファイル**:
- `tests/integration/phase2/test_phase2_comprehensive.py` (新規)

---

### Task 5.3: パフォーマンステスト

**目的**: Phase 2の変換・実行パフォーマンスを測定

**作業内容**:
- [ ] `tests/performance/test_phase2_performance.py` を作成
- [ ] 以下のパフォーマンステストを実装:
  - **変換時間測定**:
    - 1000行のCコードの変換時間
    - 大規模配列 (10000要素) の変換時間
    - 深いネスト (10レベル) の変換時間
  - **実行時間測定**:
    - エンコード付きとなしでの実行時間比較
    - オーバーヘッド計測 (目標: 2-3倍以内)
  - **メモリ使用量測定**:
    - long long型変換によるメモリ増加量
- [ ] パフォーマンスレポート生成

**完了条件**:
- パフォーマンステストが実装されている
- ベンチマーク結果がレポート形式で出力される
- Phase 1との比較データが取得できる
- オーバーヘッドが許容範囲内 (実行時間2-3倍、メモリ2倍程度)

**見積時間**: 6-10時間
**依存関係**: Task 5.2

**ファイル**:
- `tests/performance/test_phase2_performance.py` (新規)

---

### Task 5.4: エラー検出能力テスト

**目的**: AN-Encodingのエラー検出能力を定量的に検証

**作業内容**:
- [ ] `tests/error_detection/test_phase2_error_detection.py` を作成
- [ ] 以下のエラー注入テストを実装:
  - **シングルビットフリップ検出**:
    - 1ビット破損の検出率測定 (目標: 99.3%以上)
    - 10000回のランダムビットフリップ実験
  - **マルチビットフリップ検出**:
    - 2ビット破損の検出率
    - 3ビット以上の検出率
  - **特定パターンのエラー検出**:
    - 符号反転の検出
    - オーバーフローの検出
    - ゼロ化の検出
- [ ] 検出率の統計分析
- [ ] 設計仕様 (Configuration A: p_sdc = 0.007) との比較

**完了条件**:
- エラー検出テストが実装されている
- シングルビットフリップ検出率が99.3%以上
- 検出率レポートが生成される
- 設計仕様を満たしていることが確認される

**見積時間**: 8-12時間
**依存関係**: Task 5.2

**ファイル**:
- `tests/error_detection/test_phase2_error_detection.py` (新規)

---

### Task 5.5: 文書更新

**目的**: Phase 2の実装内容を反映したドキュメントを整備

**作業内容**:
- [ ] `README.md` を更新:
  - Phase 2の機能追加を記載
  - 使用例を追加 (ポインタ、配列、ビット演算、外部関数)
  - インストール手順の確認
- [ ] `docs/ARCHITECTURE.md` を更新:
  - Phase 2の新コンポーネントを追加
  - AST変換パイプラインの更新
  - 設計判断の記録
- [ ] `docs/USAGE.md` を作成:
  - コマンドライン使用例
  - サポートされる機能の一覧
  - 制限事項の明記 (Phase 2で未対応の機能)
- [ ] `docs/TESTING.md` を作成:
  - テスト実行方法
  - テストカバレッジの確認方法
  - 新規テストの追加方法
- [ ] `CHANGELOG.md` を更新:
  - Phase 2の変更内容を記録

**完了条件**:
- 5つのドキュメントがすべて更新されている
- Phase 2の全機能がドキュメント化されている
- 制限事項が明確に記載されている
- サンプルコードが動作することを確認

**見積時間**: 6-10時間
**依存関係**: Task 5.4

**ファイル**:
- `README.md`
- `docs/ARCHITECTURE.md`
- `docs/USAGE.md` (新規)
- `docs/TESTING.md` (新規)
- `CHANGELOG.md`

---

## タスク依存関係グラフ

```mermaid
graph TD
    %% Stage 0
    T0_1[Task 0.1: 既存コード調査]
    T0_2[Task 0.2: SymbolTable拡張]
    T0_3[Task 0.3: テストインフラ整備]

    %% Stage 1
    T1_1[Task 1.1: PointerHandler実装]
    T1_2[Task 1.2: ポインタ型変換]
    T1_3[Task 1.3: デリファレンスチェック挿入]
    T1_4[Task 1.4: ポインタユニットテスト]
    T1_5[Task 1.5: ポインタ統合テスト]

    %% Stage 2
    T2_1[Task 2.1: ArrayHandler実装]
    T2_2[Task 2.2: 配列要素型変換]
    T2_3[Task 2.3: 配列アクセスチェック挿入]
    T2_4[Task 2.4: 配列ユニットテスト]
    T2_5[Task 2.5: 配列統合テスト]

    %% Stage 3
    T3_1[Task 3.1: BitwiseHandler実装]
    T3_2[Task 3.2: ヘルパー関数統合]
    T3_3[Task 3.3: ビット演算ユニットテスト]
    T3_4[Task 3.4: ビット演算統合テスト]

    %% Stage 4
    T4_1[Task 4.1: ExternalFuncClassifier実装]
    T4_2[Task 4.2: ホワイトリスト整備]
    T4_3[Task 4.3: ラッパー生成]
    T4_4[Task 4.4: 外部関数ユニットテスト]
    T4_5[Task 4.5: 外部関数統合テスト]

    %% Stage 5
    T5_1[Task 5.1: Phase 1回帰テスト]
    T5_2[Task 5.2: Phase 2統合テスト]
    T5_3[Task 5.3: パフォーマンステスト]
    T5_4[Task 5.4: エラー検出能力テスト]
    T5_5[Task 5.5: 文書更新]

    %% Dependencies
    T0_1 --> T0_2
    T0_2 --> T1_1
    T0_2 --> T2_1
    T0_2 --> T3_1
    T0_2 --> T4_1

    T1_1 --> T1_2
    T1_2 --> T1_3
    T1_3 --> T1_4
    T1_4 --> T1_5

    T2_1 --> T2_2
    T2_2 --> T2_3
    T2_3 --> T2_4
    T2_4 --> T2_5

    T3_1 --> T3_2
    T3_2 --> T3_3
    T3_3 --> T3_4

    T4_1 --> T4_2
    T4_2 --> T4_3
    T4_3 --> T4_4
    T4_4 --> T4_5

    T1_5 --> T5_1
    T2_5 --> T5_1
    T3_4 --> T5_1
    T4_5 --> T5_1

    T5_1 --> T5_2
    T5_2 --> T5_3
    T5_2 --> T5_4
    T5_4 --> T5_5
```

---

## タスク実行順序 (推奨)

### Week 1: Stage 0 (準備)
1. Task 0.1: 既存コード調査
2. Task 0.2: SymbolTable拡張
3. Task 0.3: テストインフラ整備

### Week 2-4: Stage 1 (ポインタ)
1. Task 1.1: PointerHandler実装
2. Task 1.2: ポインタ型変換
3. Task 1.3: デリファレンスチェック挿入
4. Task 1.4: ポインタユニットテスト
5. Task 1.5: ポインタ統合テスト

### Week 5-7: Stage 2 (配列)
1. Task 2.1: ArrayHandler実装
2. Task 2.2: 配列要素型変換
3. Task 2.3: 配列アクセスチェック挿入
4. Task 2.4: 配列ユニットテスト
5. Task 2.5: 配列統合テスト

### Week 8-9: Stage 3 (ビット演算)
1. Task 3.1: BitwiseHandler実装
2. Task 3.2: ヘルパー関数統合
3. Task 3.3: ビット演算ユニットテスト
4. Task 3.4: ビット演算統合テスト

### Week 10-11: Stage 4 (外部関数)
1. Task 4.1: ExternalFuncClassifier実装
2. Task 4.2: ホワイトリスト整備
3. Task 4.3: ラッパー生成
4. Task 4.4: 外部関数ユニットテスト
5. Task 4.5: 外部関数統合テスト

### Week 12: Stage 5 (統合・文書化)
1. Task 5.1: Phase 1回帰テスト
2. Task 5.2: Phase 2統合テスト
3. Task 5.3: パフォーマンステスト
4. Task 5.4: エラー検出能力テスト
5. Task 5.5: 文書更新

---

## リスク管理

### 高リスクタスク

| タスク | リスク | 対策 |
|--------|--------|------|
| Task 1.3 | デリファレンス検出の複雑性 | pycparser ASTの詳細調査、小さいケースから段階的に実装 |
| Task 2.3 | 多次元配列の処理 | 1次元配列を先に完成させ、その後拡張 |
| Task 3.1 | ビット演算の網羅性 | 演算子ごとにテストケースを作成、漏れを防ぐ |
| Task 4.3 | フォーマット文字列の解析 | 単純な正規表現で対応、複雑なケースは保留 |
| Task 5.1 | Phase 1回帰テスト失敗 | 各ステージでPhase 1テストを継続実行 |

### 依存関係の注意点

- **Task 0.2** (SymbolTable拡張) は最優先
  - すべてのStage 1-4がこれに依存
- **Task 5.1** (回帰テスト) は各ステージ完了後にも実行推奨
  - 早期に問題を発見するため
- **並行実行可能なタスク**:
  - Stage 1-4は理論上並行実装可能
  - ただし、順序実装を推奨 (リスク分散のため)

---

## 成功基準

### テスト数
- **Phase 1テスト**: 132個 (すべてパス)
- **Phase 2ユニットテスト**: 125個以上
- **Phase 2統合テスト**: 25個以上
- **合計**: 282個以上

### テストカバレッジ
- **全体**: 90%以上
- **新規コンポーネント**: 95%以上

### パフォーマンス
- **実行時間オーバーヘッド**: 2-3倍以内
- **メモリ使用量**: 2倍程度

### エラー検出能力
- **シングルビットフリップ検出率**: 99.3%以上 (Configuration A)

---

## タスク進捗管理

各タスクは以下のステータスで管理:
- `[ ]` Not Started
- `[>]` In Progress
- `[x]` Completed
- `[!]` Blocked

**現在のステータス**: すべてのタスクが `[ ] Not Started`

次のステップ: Task 0.1 から開始
