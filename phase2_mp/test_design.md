# テスト設計書 - AN-Encoding Source Transformer (Phase 2)

## 1. テスト概要

### 1.1 テスト目的

Phase 2で追加される機能（ポインタ、配列、ビット演算、外部関数）の正確性、信頼性、パフォーマンスを検証する。

**主な目的**:
- ポインタ保護機能の正確性検証
- 配列サポートの完全性確認
- ビット演算の変換正確性検証
- 外部関数識別・変換の正確性確認
- Phase 1機能との互換性維持確認（回帰テスト）
- エラー検出能力の実験的評価

### 1.2 テスト範囲

**対象**:
- SymbolTable（拡張機能）
- TypeConverter（ポインタ・配列型変換）
- PointerHandler（新規コンポーネント）
- ArrayHandler（新規コンポーネント）
- BitwiseHandler（新規コンポーネント）
- ExternalFuncClassifier（新規コンポーネント）
- CheckInserter（強化機能）
- TransformerPipeline（統合）

**対象外**（Phase 2のスコープ外）:
- 多重ポインタ（`int**`）
- 関数ポインタ
- `void*`ポインタ
- 構造体・共用体
- 可変長配列（VLA）
- ポインタ値自体のエンコード
- チェック最適化

### 1.3 テスト環境

**環境**:
- Python 3.9以降
- pytest 6.0以降
- gcc（プリプロセッサおよびコンパイル用）
- pycparser（ローカルインストール済み）

**依存関係**:
- なし（スタンドアロンテスト）
- モックは使用せず、実際の変換と実行を検証

**テスト実行環境**:
- macOS（開発環境）
- Linux（主要ターゲット、CI/CD）

---

## 2. テストケース設計

### 2.1 SymbolTable（拡張機能）のテストケース

#### 2.1.1 正常系テスト

| ID | テストケース名 | 入力データ | 期待結果 | 優先度 |
|----|---------------|----------|---------|-------|
| ST001 | ポインタ情報の登録 | `SymbolInfo(name='p', is_pointer=True, pointer_level=1)` | 正常登録、`is_pointer('p') == True` | High |
| ST002 | 配列情報の登録 | `SymbolInfo(name='arr', is_array=True, array_dimensions=[10])` | 正常登録、`is_array('arr') == True` | High |
| ST003 | 関数情報の登録 | `FunctionInfo(name='foo', is_external=False)` | 正常登録、`get_function('foo')` 成功 | High |
| ST004 | 外部関数の判定 | `FunctionInfo(name='printf', is_external=True)` | `is_external_function('printf') == True` | High |
| ST005 | ポインタレベルの取得 | ポインタシンボル | `get_pointer_level('p') == 1` | Medium |
| ST006 | 配列次元の取得 | 多次元配列`[3][4]` | `get_array_dimensions('matrix') == [3, 4]` | Medium |

#### 2.1.2 異常系テスト

| ID | テストケース名 | 入力データ | 期待結果 | 優先度 |
|----|---------------|----------|---------|-------|
| ST101 | 存在しないシンボルのポインタ判定 | 未登録のシンボル名 | `is_pointer('unknown') == False` | Medium |
| ST102 | 存在しないシンボルの配列判定 | 未登録のシンボル名 | `is_array('unknown') == False` | Medium |
| ST103 | 重複シンボル登録 | 同名シンボルを2回登録 | `ValueError` 発生 | Medium |

#### 2.1.3 境界値テスト

| ID | テストケース名 | 入力データ | 期待結果 | 優先度 |
|----|---------------|----------|---------|-------|
| ST201 | 最大ポインタレベル | `pointer_level=1`（Phase 2上限） | 正常登録 | Low |
| ST202 | 空配列次元 | `array_dimensions=[]` | 正常登録 | Low |
| ST203 | 多次元配列（3次元） | `[10][20][30]` | 正常登録、取得可能 | Medium |

---

### 2.2 TypeConverter（拡張機能）のテストケース

#### 2.2.1 正常系テスト - ポインタ型変換

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| TC001 | `int*`ポインタ型変換 | `int *p;` | `long long *p;` | High |
| TC002 | `char*`ポインタ型変換 | `char *s;` | `int *s;` | High |
| TC003 | `short*`ポインタ型変換 | `short *q;` | `int *q;` | High |
| TC004 | ポインタ初期化 | `int *p = &x;` | `long long *p = &x_enc;`（変数名変換） | High |
| TC005 | 複数ポインタ宣言 | `int *p, *q;` | `long long *p, *q;` | Medium |

#### 2.2.2 正常系テスト - 配列型変換

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| TC011 | 1次元配列型変換 | `int arr[10];` | `long long arr[10];` | High |
| TC012 | 2次元配列型変換 | `int matrix[3][4];` | `long long matrix[3][4];` | High |
| TC013 | 3次元配列型変換 | `int cube[2][3][4];` | `long long cube[2][3][4];` | Medium |
| TC014 | サイズ指定なし配列 | `int arr[] = {1, 2, 3};` | `long long arr[] = {...};` | High |
| TC015 | char配列型変換 | `char str[100];` | `int str[100];` | Medium |

#### 2.2.3 異常系テスト

| ID | テストケース名 | 入力コード | 期待結果 | 優先度 |
|----|---------------|----------|---------|-------|
| TC101 | 多重ポインタ（対象外） | `int **pp;` | 警告表示、スキップ | Medium |
| TC102 | 関数ポインタ（対象外） | `int (*fp)(int);` | 警告表示、スキップ | Medium |

---

### 2.3 PointerHandler（新規）のテストケース

#### 2.3.1 正常系テスト - ポインタ宣言と初期化

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| PH001 | ポインタ宣言 | `int *p;` | `long long *p;` | High |
| PH002 | ポインタ初期化（アドレス演算子） | `int *p = &x;` | `long long *p = &x_enc;` | High |
| PH003 | NULL初期化 | `int *p = NULL;` | `long long *p = NULL;`（変更なし） | Medium |
| PH004 | 0初期化 | `int *p = 0;` | `long long *p = 0;`（変更なし） | Medium |

#### 2.3.2 正常系テスト - デリファレンス（load操作）

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| PH011 | 単純なload | `int y = *p;` | `long long y_enc = *p; an_assert(y_enc % A == 0);` | High |
| PH012 | 式中でのload | `int z = *p + 10;` | load後チェック、加算 | High |
| PH013 | 連鎖デリファレンス | `int y = *p; int z = *q;` | 各loadにチェック挿入 | Medium |

#### 2.3.3 正常系テスト - デリファレンス（store操作）

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| PH021 | 単純なstore | `*p = 20;` | `long long tmp = 20 * A; an_assert(tmp % A == 0); *p = tmp;` | High |
| PH022 | 変数代入 | `*p = x;` | `an_assert(x_enc % A == 0); *p = x_enc;` | High |
| PH023 | 式の代入 | `*p = x + y;` | 式をエンコード、チェック後store | High |

#### 2.3.4 正常系テスト - ポインタ演算

| ID | テストケース名 | 入力コード | 期待される動作 | 優先度 |
|----|---------------|----------|-------------|-------|
| PH031 | ポインタ加算 | `p + 1` | 型変更により自動調整 | High |
| PH032 | ポインタ減算 | `p - 1` | 型変更により自動調整 | High |
| PH033 | ポインタ間減算 | `p1 - p2` | 要素数を返す（型変更済み） | Medium |
| PH034 | インクリメント | `p++` | 次の要素へ（long longサイズ分） | High |
| PH035 | デクリメント | `p--` | 前の要素へ（long longサイズ分） | High |

#### 2.3.5 統合テスト - 複合パターン

| ID | テストケース名 | 入力コード | 期待される動作 | 優先度 |
|----|---------------|----------|-------------|-------|
| PH041 | Swap関数 | `void swap(int *a, int *b) {...}` | 正しく変換、実行成功 | High |
| PH042 | ポインタによる配列走査 | `for(int *p=arr; p<arr+10; p++)` | 正しく動作 | High |
| PH043 | ポインタ経由の演算 | `*p = *q + *r;` | 全loadにチェック、storeにチェック | High |

---

### 2.4 ArrayHandler（新規）のテストケース

#### 2.4.1 正常系テスト - 配列宣言と初期化

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| AH001 | 配列宣言 | `int arr[10];` | `long long arr[10];` | High |
| AH002 | 配列初期化（リスト） | `int arr[] = {1, 2, 3};` | `long long arr[] = {1*A, 2*A, 3*A};` | High |
| AH003 | 部分初期化 | `int arr[5] = {1, 2};` | `long long arr[5] = {1*A, 2*A};`（残りは0） | Medium |
| AH004 | ゼロ初期化 | `int arr[10] = {0};` | `long long arr[10] = {0};`（0はエンコードしない） | Medium |

#### 2.4.2 正常系テスト - 配列アクセス（load操作）

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| AH011 | 単純なload | `int x = arr[0];` | `long long x_enc = arr[0]; an_assert(x_enc % A == 0);` | High |
| AH012 | 変数インデックス | `int x = arr[i];` | `long long x_enc = arr[i];`（iはエンコードしない）+ チェック | High |
| AH013 | 式インデックス | `int x = arr[i+1];` | インデックス式はそのまま + チェック | Medium |

#### 2.4.3 正常系テスト - 配列アクセス（store操作）

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| AH021 | 単純なstore | `arr[0] = 10;` | `long long tmp = 10*A; an_assert(...); arr[0] = tmp;` | High |
| AH022 | 変数代入 | `arr[i] = x;` | `an_assert(x_enc % A == 0); arr[i] = x_enc;` | High |
| AH023 | ループでの代入 | `for(i=0; i<10; i++) arr[i] = i;` | 各storeにチェック | High |

#### 2.4.4 正常系テスト - 多次元配列

| ID | テストケース名 | 入力コード | 期待される動作 | 優先度 |
|----|---------------|----------|-------------|-------|
| AH031 | 2次元配列アクセス（load） | `int x = matrix[1][2];` | チェック挿入、正しく動作 | High |
| AH032 | 2次元配列アクセス（store） | `matrix[1][2] = 5;` | チェック挿入、正しく動作 | High |
| AH033 | 2次元配列初期化 | `int m[2][3] = {{1,2,3},{4,5,6}};` | 全要素エンコード | Medium |
| AH034 | 3次元配列アクセス | `cube[0][1][2] = 10;` | 正しく変換 | Low |

#### 2.4.5 正常系テスト - 配列とポインタの関係

| ID | テストケース名 | 入力コード | 期待される動作 | 優先度 |
|----|---------------|----------|-------------|-------|
| AH041 | 配列名のポインタ変換 | `int *p = arr;` | `long long *p = arr;`（型一致） | High |
| AH042 | ポインタによる配列アクセス | `*(arr + i)` | 正しく動作 | Medium |
| AH043 | 配列を関数引数に | `void f(int arr[])` → `void f(long long arr[])` | 正しく変換 | High |

#### 2.4.6 統合テスト - 複合パターン

| ID | テストケース名 | 入力コード | 期待される動作 | 優先度 |
|----|---------------|----------|-------------|-------|
| AH051 | 配列の合計値計算 | `for(...) sum += arr[i];` | 正しく計算 | High |
| AH052 | バブルソート | 配列ソートアルゴリズム | 正しくソート動作 | High |
| AH053 | 線形探索 | 配列内の値検索 | 正しく検索 | Medium |
| AH054 | 行列演算（加算） | 2次元配列の加算 | 正しく計算 | Medium |

---

### 2.5 BitwiseHandler（新規）のテストケース

#### 2.5.1 正常系テスト - 基本ビット演算

| ID | テストケース名 | 入力コード | 期待される変換パターン | 優先度 |
|----|---------------|----------|-------------------|-------|
| BH001 | AND演算 | `int c = a & b;` | デコード→AND→エンコード | High |
| BH002 | OR演算 | `int c = a \| b;` | デコード→OR→エンコード | High |
| BH003 | XOR演算 | `int c = a ^ b;` | デコード→XOR→エンコード | High |
| BH004 | NOT演算 | `int c = ~a;` | デコード→NOT→エンコード | High |
| BH005 | 複合ビット演算 | `int c = (a & b) \| c;` | ネストした変換 | Medium |

#### 2.5.2 正常系テスト - シフト演算

| ID | テストケース名 | 入力コード | 期待される変換パターン | 優先度 |
|----|---------------|----------|-------------------|-------|
| BH011 | 左シフト（定数） | `int c = a << 2;` | デコード→シフト→エンコード（2はそのまま） | High |
| BH012 | 右シフト（定数） | `int c = a >> 3;` | デコード→シフト→エンコード（3はそのまま） | High |
| BH013 | 左シフト（変数） | `int c = a << n;` | nはエンコードしない | Medium |
| BH014 | 右シフト（変数） | `int c = a >> n;` | nはエンコードしない | Medium |

#### 2.5.3 正常系テスト - 型整合性

| ID | テストケース名 | 入力コード | 期待される動作 | 優先度 |
|----|---------------|----------|-------------|-------|
| BH021 | int型でのAND | `int a=10, b=12; int c = a & b;` | `c == 8` | High |
| BH022 | ビット幅の維持 | 負数でのビット演算 | 元の型にキャスト | Medium |

#### 2.5.4 統合テスト - 実用パターン

| ID | テストケース名 | 入力コード | 期待される動作 | 優先度 |
|----|---------------|----------|-------------|-------|
| BH031 | ビットマスク | `int flags = value & 0xFF;` | 正しくマスク | High |
| BH032 | フラグ設定 | `flags \|= FLAG_BIT;` | 正しく設定 | Medium |
| BH033 | フラグクリア | `flags &= ~FLAG_BIT;` | 正しくクリア | Medium |
| BH034 | ビットカウント | ビット数を数えるループ | 正しく計算 | Low |
| BH035 | XOR暗号化 | `encrypted = data ^ key;` | 正しく暗号化・復号 | Low |

---

### 2.6 ExternalFuncClassifier（新規）のテストケース

#### 2.6.1 正常系テスト - 関数識別

| ID | テストケース名 | 入力データ | 期待される判定 | 優先度 |
|----|---------------|----------|-------------|-------|
| EF001 | printf識別 | `printf(...)` | 外部関数 | High |
| EF002 | scanf識別 | `scanf(...)` | 外部関数 | High |
| EF003 | abs識別 | `abs(...)` | 外部関数 | High |
| EF004 | malloc識別 | `malloc(...)` | 外部関数 | High |
| EF005 | ユーザー定義関数（定義あり） | `int foo() {...}` | ユーザー定義 | High |
| EF006 | ユーザー定義関数（宣言のみ） | `int bar();`（定義なし） | ユーザー定義（保守的） | Medium |

#### 2.6.2 正常系テスト - printf系変換

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| EF011 | 単純なprintf | `printf("x = %d\n", x);` | `printf("x = %lld\n", an_decode(x_enc));` | High |
| EF012 | 複数引数printf | `printf("%d %d\n", x, y);` | 各引数をan_decode、%d→%lld | High |
| EF013 | 16進数表示 | `printf("%x\n", x);` | `%x → %llx` | Medium |
| EF014 | fprintf | `fprintf(stderr, "%d\n", x);` | 同様に変換 | Medium |

#### 2.6.3 正常系テスト - scanf系変換

| ID | テストケース名 | 入力コード | 期待される変換パターン | 優先度 |
|----|---------------|----------|-------------------|-------|
| EF021 | 単純なscanf | `scanf("%d", &x);` | 一時変数生成→scanf→an_encode | High |
| EF022 | 複数変数scanf | `scanf("%d %d", &x, &y);` | 各変数ごとに変換 | High |

#### 2.6.4 正常系テスト - 戻り値を持つ関数

| ID | テストケース名 | 入力コード | 期待される変換後 | 優先度 |
|----|---------------|----------|---------------|-------|
| EF031 | abs関数 | `int y = abs(x);` | `long long y_enc = an_encode(abs(an_decode(x_enc)));` | High |
| EF032 | sqrt関数 | `int y = sqrt(x);` | 同様にデコード・エンコード | Medium |

#### 2.6.5 統合テスト - 複合パターン

| ID | テストケース名 | 入力コード | 期待される動作 | 優先度 |
|----|---------------|----------|-------------|-------|
| EF041 | printfとscanfの組み合わせ | 入力→計算→出力 | 正しく動作 | High |
| EF042 | 数学関数の連鎖 | `abs(sqrt(...))` | 正しく変換 | Medium |

---

### 2.7 CheckInserter（強化機能）のテストケース

#### 2.7.1 正常系テスト - load操作チェック

| ID | テストケース名 | 入力コード | 期待されるチェック | 優先度 |
|----|---------------|----------|----------------|-------|
| CI001 | ポインタload後チェック | `int y = *p;` | `an_assert(y_enc % A == 0);` | High |
| CI002 | 配列load後チェック | `int x = arr[i];` | `an_assert(x_enc % A == 0);` | High |

#### 2.7.2 正常系テスト - store操作チェック

| ID | テストケース名 | 入力コード | 期待されるチェック | 優先度 |
|----|---------------|----------|----------------|-------|
| CI011 | ポインタstore前チェック | `*p = value;` | `an_assert(value_enc % A == 0);` | High |
| CI012 | 配列store前チェック | `arr[i] = value;` | `an_assert(value_enc % A == 0);` | High |

#### 2.7.3 正常系テスト - デコード前チェック

| ID | テストケース名 | 入力コード | 期待されるチェック | 優先度 |
|----|---------------|----------|----------------|-------|
| CI021 | ビット演算前チェック | `a & b` | 各オペランドにチェック | High |
| CI022 | 外部関数呼び出し前チェック | `printf("%d", x)` | `an_decode`内でチェック | High |

---

### 2.8 統合テストシナリオ

#### シナリオ1: ポインタを使用するプログラム（Swap関数）

**テストID**: INT001
**優先度**: High

1. **前提条件**: Phase 2実装完了、変換パイプライン正常動作
2. **テスト手順**:
   ```c
   // input.c
   int main() {
       int x = 10, y = 20;
       int *p = &x, *q = &y;
       int temp = *p;
       *p = *q;
       *q = temp;
       return 0;
   }
   ```
   - Step 1: `an-transformer input.c -o output.c`
   - Step 2: `gcc output.c -o program`
   - Step 3: `./program`
   - Step 4: 結果確認（x=20, y=10）

3. **期待結果**:
   - 変換成功
   - コンパイル成功
   - 実行成功、正しい結果
   - チェックが適切に挿入されている

#### シナリオ2: 配列ソートプログラム（バブルソート）

**テストID**: INT002
**優先度**: High

1. **前提条件**: Phase 2実装完了
2. **テスト手順**:
   ```c
   // sort.c
   void swap(int *a, int *b) {
       int temp = *a;
       *a = *b;
       *b = temp;
   }

   int main() {
       int arr[5] = {5, 2, 8, 1, 9};
       for (int i = 0; i < 5; i++) {
           for (int j = 0; j < 4; j++) {
               if (arr[j] > arr[j+1]) {
                   swap(&arr[j], &arr[j+1]);
               }
           }
       }
       return 0;
   }
   ```
   - Step 1: 変換
   - Step 2: コンパイル
   - Step 3: 実行
   - Step 4: 結果確認（ソート済み: 1, 2, 5, 8, 9）

3. **期待結果**: 正しくソートされる

#### シナリオ3: ビット演算プログラム

**テストID**: INT003
**優先度**: High

1. **前提条件**: Phase 2実装完了
2. **テスト手順**:
   ```c
   // bitwise.c
   int main() {
       int a = 0b1010;  // 10
       int b = 0b1100;  // 12
       int c_and = a & b;
       int c_or = a | b;
       int c_xor = a ^ b;
       return 0;
   }
   ```
   - Step 1: 変換
   - Step 2: コンパイル
   - Step 3: 実行
   - Step 4: 結果確認（c_and=8, c_or=14, c_xor=6）

3. **期待結果**: 正しいビット演算結果

#### シナリオ4: 外部関数使用プログラム

**テストID**: INT004
**優先度**: High

1. **前提条件**: Phase 2実装完了
2. **テスト手順**:
   ```c
   // external.c
   #include <stdio.h>
   #include <stdlib.h>

   int main() {
       int x = 42;
       printf("x = %d\n", x);

       int y = abs(-15);
       printf("abs(-15) = %d\n", y);

       return 0;
   }
   ```
   - Step 1: 変換
   - Step 2: コンパイル
   - Step 3: 実行
   - Step 4: 出力確認（"x = 42", "abs(-15) = 15"）

3. **期待結果**: 正しい出力

#### シナリオ5: エラー注入テスト

**テストID**: INT005
**優先度**: High

1. **前提条件**: Phase 2実装完了
2. **テスト手順**:
   ```c
   // error_injection.c
   #ifdef AN_ENCODING_TEST
   void inject_bit_flip(long long *addr) {
       *addr ^= 1;  // 最下位ビット反転
   }
   #endif

   int main() {
       int x = 10;
       int *p = &x;

   #ifdef AN_ENCODING_TEST
       inject_bit_flip((long long*)p);
   #endif

       int y = *p;  // ここでan_assertが発火するはず
       return 0;
   }
   ```
   - Step 1: `-DAN_ENCODING_TEST`付きで変換・コンパイル
   - Step 2: 実行
   - Step 3: エラー検出確認

3. **期待結果**:
   - "AN-Encoding Error: Invalid code word detected!"
   - exit(142)で終了

---

## 3. テストデータ設計

### 3.1 マスタデータ

```python
# test_data.py

# 正常系データ
VALID_POINTER_CODE = """
int main() {
    int x = 10;
    int *p = &x;
    int y = *p;
    *p = 20;
    return 0;
}
"""

VALID_ARRAY_CODE = """
int main() {
    int arr[5] = {1, 2, 3, 4, 5};
    int sum = 0;
    for (int i = 0; i < 5; i++) {
        sum += arr[i];
    }
    return 0;
}
"""

VALID_BITWISE_CODE = """
int main() {
    int a = 10, b = 12;
    int c = a & b;
    return 0;
}
"""

VALID_EXTERNAL_CODE = """
#include <stdio.h>
int main() {
    int x = 42;
    printf("x = %d\\n", x);
    return 0;
}
"""

# 異常系データ
INVALID_MULTI_POINTER = """
int main() {
    int **pp;  // Phase 2対象外
    return 0;
}
"""

INVALID_FUNCTION_POINTER = """
int main() {
    int (*fp)(int);  // Phase 2対象外
    return 0;
}
"""

# 境界値データ
BOUNDARY_3D_ARRAY = """
int main() {
    int cube[2][3][4];
    cube[0][1][2] = 10;
    return 0;
}
"""

BOUNDARY_LARGE_ARRAY = """
int main() {
    int arr[10000];  // 大きな配列
    return 0;
}
"""
```

### 3.2 期待される変換結果（サンプル）

```python
# expected_transformations.py

EXPECTED_POINTER_TRANSFORM = """
#define AN_A 58659

static inline void an_assert(long long check_value) { ... }

int main() {
    long long x_enc = 10 * AN_A;
    long long *p = &x_enc;

    long long y_enc = *p;
    an_assert(y_enc % AN_A == 0);

    long long tmp_enc = 20 * AN_A;
    an_assert(tmp_enc % AN_A == 0);
    *p = tmp_enc;

    return 0;
}
"""

EXPECTED_ARRAY_TRANSFORM = """
#define AN_A 58659

int main() {
    long long arr[5] = {1 * AN_A, 2 * AN_A, 3 * AN_A, 4 * AN_A, 5 * AN_A};
    long long sum_enc = 0 * AN_A;

    for (long long i_enc = 0 * AN_A; i_enc < 5 * AN_A; i_enc += 1 * AN_A) {
        long long tmp = arr[i_enc];
        an_assert(tmp % AN_A == 0);
        sum_enc += tmp;
    }

    return 0;
}
"""
```

---

## 4. パフォーマンステスト

### 4.1 変換速度テスト

**テストID**: PERF001
**優先度**: Medium

| テストケース | 入力サイズ | 目標変換時間 |
|------------|----------|-----------|
| 小規模プログラム | 100行 | < 0.1秒 |
| 中規模プログラム | 1000行 | < 1秒 |
| 大規模プログラム | 5000行 | < 5秒 |

**測定方法**:
```python
import time

start = time.time()
pipeline.transform(input_file, output_file)
elapsed = time.time() - start
assert elapsed < target_time
```

### 4.2 実行時オーバーヘッド測定

**テストID**: PERF002
**優先度**: High

| ベンチマークプログラム | 目標オーバーヘッド |
|-------------------|--------------|
| 配列合計計算（10000要素） | 5× - 10× |
| バブルソート（1000要素） | 5× - 10× |
| ビット演算ループ（10000回） | 5× - 10× |

**測定方法**:
```c
// benchmark.c
#include <time.h>

int main() {
    clock_t start = clock();

    // ベンチマーク処理
    int arr[10000];
    for (int i = 0; i < 10000; i++) arr[i] = i;
    int sum = 0;
    for (int i = 0; i < 10000; i++) sum += arr[i];

    clock_t end = clock();
    double time_used = ((double)(end - start)) / CLOCKS_PER_SEC;
    printf("Time: %f\n", time_used);
    return 0;
}
```

**比較**: 元のプログラムと変換後のプログラムの実行時間を測定

### 4.3 メモリオーバーヘッド測定

**テストID**: PERF003
**優先度**: Low

- 配列のメモリ使用量が約2倍（int → long long）
- プログラム全体のメモリ使用量測定

---

## 5. エラー検出能力テスト

### 5.1 ビットフリップ注入テスト

**テストID**: ERR001
**優先度**: High

```c
// bit_flip_test.c
void inject_single_bit_flip(long long *addr) {
    *addr ^= (1 << rand() % 64);  // ランダムビット反転
}

int main() {
    int x = 100;
    int *p = &x;

    // ビットフリップ注入
    inject_single_bit_flip((long long*)p);

    // load時にエラー検出されるはず
    int y = *p;

    return 0;
}
```

**期待結果**:
- エラー検出率: 目標 > 90%
- 論文値（Configuration A）: p_sdc = 0.007（CPU faults）

### 5.2 複数エラー注入テスト

**テストID**: ERR002
**優先度**: Medium

- ポインタと配列に同時にエラー注入
- 期待: 最初のエラーで検出

---

## 6. 回帰テスト（Phase 1互換性）

### 6.1 Phase 1テストスイート実行

**テストID**: REG001
**優先度**: Critical

**テストケース**:
- Phase 1のユニットテスト: 113個
- Phase 1の統合テスト: 19個
- **合計**: 132個全て成功すること

**実行方法**:
```bash
pytest tests/unit/ -k "not phase2"
pytest tests/integration/ -k "not phase2"
```

**合格基準**: 132個全て成功（100%成功率）

---

## 7. テスト実行計画

### 7.1 実行順序

#### Phase 1: 単体テスト（コンポーネント別）

1. **SymbolTable拡張テスト** (ST001-ST203)
   - 期間: 1日
   - 実施者: 開発者
   - 合格基準: 全テスト成功

2. **TypeConverter拡張テスト** (TC001-TC102)
   - 期間: 2日
   - 実施者: 開発者
   - 合格基準: 正常系全て成功、異常系で適切な警告

3. **PointerHandlerテスト** (PH001-PH043)
   - 期間: 3日
   - 実施者: 開発者
   - 合格基準: 全テスト成功

4. **ArrayHandlerテスト** (AH001-AH054)
   - 期間: 3日
   - 実施者: 開発者
   - 合格基準: 全テスト成功

5. **BitwiseHandlerテスト** (BH001-BH035)
   - 期間: 2日
   - 実施者: 開発者
   - 合格基準: 全テスト成功

6. **ExternalFuncClassifierテスト** (EF001-EF042)
   - 期間: 2日
   - 実施者: 開発者
   - 合格基準: 全テスト成功

7. **CheckInserterテスト** (CI001-CI022)
   - 期間: 1日
   - 実施者: 開発者
   - 合格基準: 全テスト成功

#### Phase 2: 統合テスト

8. **統合テストシナリオ** (INT001-INT005)
   - 期間: 2日
   - 実施者: 開発者
   - 合格基準: 全シナリオ成功

#### Phase 3: パフォーマンス・エラー検出テスト

9. **パフォーマンステスト** (PERF001-PERF003)
   - 期間: 1日
   - 実施者: 開発者
   - 合格基準: 目標値達成

10. **エラー検出能力テスト** (ERR001-ERR002)
    - 期間: 1日
    - 実施者: 開発者
    - 合格基準: 検出率 > 90%

#### Phase 4: 回帰テスト

11. **Phase 1互換性テスト** (REG001)
    - 期間: 0.5日
    - 実施者: 開発者
    - 合格基準: 132個全て成功

### 7.2 合格基準

**総合的な合格基準**:

1. **テスト数**:
   - Phase 1回帰テスト: 132個成功（100%）
   - Phase 2ユニットテスト: 125個以上成功（目標: 100%）
   - Phase 2統合テスト: 25個以上成功（目標: 100%）
   - **総計**: 282個以上

2. **カバレッジ**:
   - コードカバレッジ: 90%以上
   - 機能カバレッジ: 100%（全機能がテストされている）

3. **パフォーマンス**:
   - 変換速度: 1000行/秒以上
   - 実行時オーバーヘッド: 5× - 10×

4. **エラー検出**:
   - ビットフリップ検出率: 90%以上

5. **品質**:
   - 既知のバグ: 0個
   - Critical/Highの未解決問題: 0個

---

## 8. リスクと対策

| リスク | 影響度 | 発生確率 | 対策 |
|-------|-------|---------|------|
| ポインタ演算の複雑さによるバグ | High | Medium | 十分なテストケース、段階的実装 |
| 配列インデックスエンコードの誤り | High | Low | テストで明示的に検証 |
| ビット演算の変換ミス | Medium | Medium | 実値での検証テスト |
| 外部関数識別の誤判定 | Medium | Medium | ホワイトリスト検証、保守的判定 |
| Phase 1機能の破損 | Critical | Low | 回帰テスト自動化、CI/CD統合 |
| パフォーマンス基準未達 | Medium | Medium | 早期ベンチマーク、最適化検討 |
| エラー検出率の低下 | High | Low | エラー注入テストの充実 |
| テスト工数の超過 | Medium | High | パラメータ化テスト、自動生成 |

---

## 9. テスト自動化戦略

### 9.1 自動化対象

**完全自動化**:
- 全ユニットテスト（pytest）
- 統合テスト（pytest + 実行検証）
- 回帰テスト（Phase 1テストスイート）
- パフォーマンステスト（ベンチマーク自動実行）

**半自動化**:
- エラー注入テスト（ランダム性あり、複数回実行）
- 大規模プログラムでの動作確認

### 9.2 テストフレームワーク

```python
# pytest設定
# conftest.py

import pytest
from pathlib import Path
from an_transformer.pipeline import TransformerPipeline

@pytest.fixture
def pipeline():
    """変換パイプラインのフィクスチャ"""
    return TransformerPipeline()

@pytest.fixture
def temp_dir(tmp_path):
    """一時ディレクトリ"""
    return tmp_path

@pytest.fixture
def compile_and_run():
    """コンパイル・実行ヘルパー"""
    def _compile_and_run(c_file, expected_output=None):
        import subprocess

        # コンパイル
        exe = c_file.with_suffix('.out')
        result = subprocess.run(
            ['gcc', str(c_file), '-o', str(exe)],
            capture_output=True, text=True
        )
        assert result.returncode == 0, f"Compile failed: {result.stderr}"

        # 実行
        result = subprocess.run([str(exe)], capture_output=True, text=True)

        if expected_output:
            assert result.stdout == expected_output

        return result

    return _compile_and_run
```

### 9.3 CI/CD統合

**GitHub Actions設定例**:

```yaml
# .github/workflows/test.yml
name: Test Phase 2

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v2

    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9

    - name: Install dependencies
      run: |
        pip install pytest pytest-cov

    - name: Run Phase 1 regression tests
      run: |
        pytest tests/unit/ tests/integration/ -k "not phase2" -v

    - name: Run Phase 2 unit tests
      run: |
        pytest tests/unit/ -k "phase2" -v --cov=src/an_transformer

    - name: Run Phase 2 integration tests
      run: |
        pytest tests/integration/ -k "phase2" -v

    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

### 9.4 パラメータ化テスト

```python
# 例: ポインタ型変換のパラメータ化テスト
import pytest

@pytest.mark.parametrize("input_type,expected_type", [
    ("int *p", "long long *p"),
    ("char *s", "int *s"),
    ("short *q", "int *q"),
])
def test_pointer_type_conversion(pipeline, input_type, expected_type):
    code = f"int main() {{ {input_type}; return 0; }}"
    result = pipeline.transform_string(code)
    assert expected_type in result
```

---

## 10. テストメトリクス

### 10.1 収集するメトリクス

1. **テスト実行結果**:
   - 成功数、失敗数、スキップ数
   - 成功率（%）

2. **カバレッジ**:
   - ラインカバレッジ（%）
   - ブランチカバレッジ（%）
   - 関数カバレッジ（%）

3. **パフォーマンス**:
   - 変換時間（平均、最大、最小）
   - 実行時オーバーヘッド（倍率）

4. **エラー検出**:
   - ビットフリップ検出率（%）
   - SDC率（Silent Data Corruption）

### 10.2 レポーティング

- **日次レポート**: テスト実行結果サマリー
- **週次レポート**: カバレッジ推移、パフォーマンス推移
- **マイルストーンレポート**: Stage完了時の総合レポート

---

**テスト設計書作成日**: 2025-10-25
**バージョン**: v1.0
**作成者**: Claude (Sonnet 4.5)
**承認待ち**: ユーザーレビュー
