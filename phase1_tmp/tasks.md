# タスクリスト - AN-Encoding Source Transformer (Phase 1: MVP)

## 概要

- **総タスク数**: 28タスク
- **推定作業時間**: 約40-60時間 (5-8日間)
- **優先度**: 高
- **目標**: Phase 1 (MVP) の完成 - 整数変数と基本演算のAN-encoding変換

## タスク一覧

### Phase 1: 準備・環境構築 (推定: 2-3時間)

#### Task 1.1: プロジェクト構造の作成

- [ ] プロジェクトルートディレクトリ構造の作成
  - `src/an_transformer/` (メインパッケージ)
  - `tests/` (テストディレクトリ)
  - `examples/` (サンプルCファイル)
- [ ] `setup.py` または `pyproject.toml` の作成
- [ ] `README.md` の基本構造作成
- [ ] `.gitignore` の作成 (Python用)
- **完了条件**: プロジェクト構造が作成され、`pip install -e .` でインストール可能
- **依存**: なし
- **推定時間**: 30分

#### Task 1.2: 開発環境のセットアップ

- [ ] Python 3.7以上の環境確認
- [ ] 必要なライブラリのインストール
  - `pycparser`
  - `pytest` (テスト用)
- [ ] `requirements.txt` または `pyproject.toml` に依存関係を記載
- [ ] pycparserの動作確認 (簡単なパーステスト)
- **完了条件**: 全依存関係がインストールされ、pycparserが動作する
- **依存**: Task 1.1
- **推定時間**: 30分

#### Task 1.3: サンプルCファイルの準備

- [ ] `examples/test_simple.c` の作成 (単純な加算)
- [ ] `examples/test_arithmetic.c` の作成 (四則演算)
- [ ] `examples/test_function.c` の作成 (ユーザー定義関数)
- [ ] `examples/test_comparison.c` の作成 (比較演算)
- [ ] 各ファイルの期待される出力を文書化
- **完了条件**: Phase 1のテストに使用する全サンプルファイルが作成される
- **依存**: Task 1.1
- **推定時間**: 1時間

### Phase 2: 基盤コンポーネントの実装 (推定: 6-8時間)

#### Task 2.1: HelperFunctionWriterの実装

- [ ] `src/an_transformer/helper_functions.py` の作成
- [ ] `HelperFunctionWriter` クラスの実装
- [ ] `get_helper_functions()` メソッドの実装
  - `an_assert()` 関数の定義
  - `an_decode()` 関数の定義
  - `an_encode()` 関数の定義
- [ ] ユニットテストの作成 (`tests/test_helper_functions.py`)
- **完了条件**: ヘルパー関数のCコードが正しく生成され、テストが通る
- **依存**: Task 1.1
- **推定時間**: 1時間

#### Task 2.2: SymbolTableの実装

- [ ] `src/an_transformer/symbol_table.py` の作成
- [ ] `TypeKind` Enumの定義
- [ ] `SymbolInfo` dataclassの定義
- [ ] `SymbolTable` クラスの実装
  - `enter_scope()` メソッド
  - `exit_scope()` メソッド
  - `add_symbol()` メソッド
  - `get_symbol()` メソッド
  - `is_encoded()` メソッド
- [ ] ユニットテストの作成 (`tests/test_symbol_table.py`)
  - スコープ管理のテスト
  - シンボル追加・取得のテスト
- **完了条件**: SymbolTableが正しく動作し、全テストが通る
- **依存**: Task 1.1
- **推定時間**: 2時間

#### Task 2.3: Preprocessorの実装

- [ ] `src/an_transformer/preprocessor.py` の作成
- [ ] `PreprocessorConfig` dataclassの定義
- [ ] `Preprocessor` クラスの実装
  - `preprocess()` メソッド
  - `subprocess` を使用した `cpp -E` の実行
  - エラーハンドリング
- [ ] fake_libc_includeのパス設定
- [ ] ユニットテストの作成 (`tests/test_preprocessor.py`)
  - プリプロセス成功のテスト
  - プリプロセス失敗のテスト
- **完了条件**: Cファイルのプリプロセスが正常に動作し、テストが通る
- **依存**: Task 1.2
- **推定時間**: 2時間

#### Task 2.4: Parserの実装

- [ ] `src/an_transformer/parser.py` の作成
- [ ] `Parser` クラスの実装
  - `parse()` メソッド
  - `pycparser.parse_file()` の使用
  - fake_libc_includeの設定
  - エラーハンドリング
- [ ] ユニットテストの作成 (`tests/test_parser.py`)
  - 正常なパースのテスト
  - パース失敗のテスト
- **完了条件**: プリプロセス済みCファイルがASTに変換され、テストが通る
- **依存**: Task 2.3
- **推定時間**: 1.5時間

### Phase 3: AST変換コンポーネントの実装 (推定: 16-20時間)

#### Task 3.1: TypeConverterの実装 (基本型)

- [ ] `src/an_transformer/type_converter.py` の作成
- [ ] `TypeConverter` クラスの実装 (c_ast.NodeVisitorを継承)
- [ ] `convert_type()` メソッドの実装
  - `char` → `int` の変換
  - `short` → `int` の変換
  - `int` → `long long` の変換
- [ ] `visit_Decl()` メソッドの実装
- [ ] ユニットテストの作成 (`tests/test_type_converter.py`)
  - 各型変換のテスト
  - ASTノードの変換テスト
- **完了条件**: 整数型の変換が正しく動作し、テストが通る
- **依存**: Task 2.2
- **推定時間**: 3時間

#### Task 3.2: TypeConverterの実装 (関数型)

- [ ] `visit_FuncDef()` メソッドの実装
  - 関数パラメータの型変換
  - 戻り値の型変換
- [ ] シンボルテーブルへのパラメータ登録
- [ ] ユニットテストの追加
  - 関数定義の型変換テスト
  - パラメータ型変換のテスト
- **完了条件**: 関数の型変換が正しく動作し、テストが通る
- **依存**: Task 3.1
- **推定時間**: 2時間

#### Task 3.3: ValueEncoderの実装 (定数エンコード)

- [ ] `src/an_transformer/value_encoder.py` の作成
- [ ] `ValueEncoder` クラスの実装 (c_ast.NodeVisitorを継承)
- [ ] `visit_Constant()` メソッドの実装
  - 整数定数を `n * A` に変換
  - BinaryOpノードの生成
- [ ] ユニットテストの作成 (`tests/test_value_encoder.py`)
  - 定数エンコードのテスト
  - 異なる型の定数のテスト
- **完了条件**: 定数がエンコードされ、テストが通る
- **依存**: Task 2.2
- **推定時間**: 2時間

#### Task 3.4: ValueEncoderの実装 (変数初期化)

- [ ] `visit_Decl()` メソッドの実装
  - 変数初期化式のエンコード
  - 定数初期化のエンコード
  - 変数初期化の処理 (既にエンコード済み)
- [ ] ユニットテストの追加
  - 変数宣言と初期化のテスト
- **完了条件**: 変数初期化式が正しくエンコードされ、テストが通る
- **依存**: Task 3.3
- **推定時間**: 1.5時間

#### Task 3.5: OperationEncoderの実装 (加算・減算)

- [ ] `src/an_transformer/operation_encoder.py` の作成
- [ ] `OperationEncoder` クラスの実装 (c_ast.NodeVisitorを継承)
- [ ] `visit_BinaryOp()` メソッドの実装 (加算・減算)
  - `+` 演算子: そのまま保持
  - `-` 演算子: そのまま保持
- [ ] ユニットテストの作成 (`tests/test_operation_encoder.py`)
  - 加算演算のテスト
  - 減算演算のテスト
- **完了条件**: 加算・減算演算が正しく処理され、テストが通る
- **依存**: Task 2.2
- **推定時間**: 2時間

#### Task 3.6: OperationEncoderの実装 (乗算・除算)

- [ ] `visit_BinaryOp()` メソッドの拡張 (乗算・除算)
  - `*` 演算子: `(m_enc * n_enc) / A` に変換
  - `/` 演算子: `(m_enc * A) / n_enc` に変換
- [ ] 複雑なASTノード構造の生成
- [ ] ユニットテストの追加
  - 乗算演算のテスト
  - 除算演算のテスト
  - ネストした演算のテスト
- **完了条件**: 乗算・除算演算が正しく変換され、テストが通る
- **依存**: Task 3.5
- **推定時間**: 3時間

#### Task 3.7: OperationEncoderの実装 (比較演算)

- [ ] `visit_BinaryOp()` メソッドの拡張 (比較演算)
  - `==`, `!=`, `<`, `>`, `<=`, `>=` : そのまま保持
- [ ] ユニットテストの追加
  - 各比較演算のテスト
- **完了条件**: 比較演算が正しく処理され、テストが通る
- **依存**: Task 3.5
- **推定時間**: 1時間

#### Task 3.8: FunctionTransformerの実装

- [ ] `src/an_transformer/function_transformer.py` の作成
- [ ] `FunctionTransformer` クラスの実装 (c_ast.NodeVisitorを継承)
- [ ] `visit_FuncDef()` メソッドの実装
  - TypeConverterを使用した型変換
  - パラメータのシンボルテーブル登録
  - 関数内変数のスキャン
- [ ] ユニットテストの作成 (`tests/test_function_transformer.py`)
  - 関数定義の変換テスト
  - パラメータ処理のテスト
- **完了条件**: ユーザー定義関数が正しく変換され、テストが通る
- **依存**: Task 3.2
- **推定時間**: 2.5時間

#### Task 3.9: CheckInserterの実装 (Phase 1最小限)

- [ ] `src/an_transformer/check_inserter.py` の作成
- [ ] `CheckInserter` クラスの実装 (c_ast.NodeVisitorを継承)
- [ ] `create_check()` メソッドの実装
  - `an_assert(v_enc % A == 0)` のASTノード生成
- [ ] Phase 1では最小限のチェックのみ実装
- [ ] ユニットテストの作成 (`tests/test_check_inserter.py`)
  - チェック生成のテスト
- **完了条件**: チェック挿入の基礎が実装され、テストが通る
- **依存**: Task 2.2
- **推定時間**: 1.5時間

### Phase 4: コード生成とパイプライン統合 (推定: 6-8時間)

#### Task 4.1: CodeGeneratorの実装

- [ ] `src/an_transformer/code_generator.py` の作成
- [ ] `CodeGenerator` クラスの実装
- [ ] `generate()` メソッドの実装
  - pycparser.c_generator.CGeneratorの使用
  - ヘルパー関数の挿入
  - フォーマット処理
- [ ] ユニットテストの作成 (`tests/test_code_generator.py`)
  - AST→Cコード変換のテスト
  - ヘルパー関数挿入のテスト
- **完了条件**: ASTからCコードが正しく生成され、テストが通る
- **依存**: Task 2.1
- **推定時間**: 2時間

#### Task 4.2: TransformerPipelineの実装 (初期構造)

- [ ] `src/an_transformer/pipeline.py` の作成
- [ ] `TransformConfig` dataclassの定義
- [ ] `TransformerPipeline` クラスの実装
- [ ] `__init__()` メソッドの実装
  - 全コンポーネントの初期化
  - SymbolTableの共有
- [ ] `transform()` メソッドの骨格実装
- **完了条件**: パイプラインクラスが作成され、コンポーネントが初期化される
- **依存**: Task 2.1, 2.2, 2.3, 2.4, 3.1-3.9, 4.1
- **推定時間**: 2時間

#### Task 4.3: TransformerPipelineの実装 (変換ロジック)

- [ ] `transform()` メソッドの完全実装
  - Step 1: プリプロセス
  - Step 2: パース
  - Step 3: AST変換パイプライン
    - FunctionTransformer
    - TypeConverter
    - ValueEncoder
    - OperationEncoder
    - CheckInserter
  - Step 4: コード生成
- [ ] エラーハンドリングの実装
- [ ] ログ出力の実装 (オプション)
- [ ] 統合テストの作成 (`tests/test_pipeline.py`)
  - エンドツーエンドの変換テスト
- **完了条件**: パイプライン全体が動作し、統合テストが通る
- **依存**: Task 4.2
- **推定時間**: 3時間

### Phase 5: CLIとユーザーインターフェース (推定: 3-4時間)

#### Task 5.1: CLIの実装

- [ ] `src/an_transformer/cli.py` の作成
- [ ] `CLI` クラスの実装
- [ ] `_create_parser()` メソッドの実装
  - `input_file` 引数
  - `-o, --output` オプション
  - `--encoding-constant` オプション
  - `--no-checks` オプション
  - `--cpp-path` オプション
  - `-v, --verbose` オプション
- [ ] `run()` メソッドの実装
  - 引数パース
  - TransformerPipelineの呼び出し
  - エラーハンドリング
- [ ] エントリーポイントの作成 (`src/an_transformer/__main__.py`)
- **完了条件**: CLIが動作し、コマンドラインから実行可能
- **依存**: Task 4.3
- **推定時間**: 2時間

#### Task 5.2: エントリーポイントとパッケージング

- [ ] `setup.py` または `pyproject.toml` にエントリーポイント追加
  - `an-transformer` コマンドの登録
- [ ] パッケージのインストールテスト
- [ ] コマンドラインからの実行テスト
- **完了条件**: `an-transformer` コマンドがインストールされ、実行可能
- **依存**: Task 5.1
- **推定時間**: 30分

#### Task 5.3: ヘルプとドキュメント

- [ ] `--help` の出力内容の充実
- [ ] `README.md` の更新
  - インストール方法
  - 使用方法
  - サンプル実行例
- [ ] `examples/README.md` の作成
  - 各サンプルファイルの説明
  - 期待される変換結果
- **完了条件**: ドキュメントが整備され、ユーザーが使用方法を理解できる
- **依存**: Task 5.2
- **推定時間**: 1.5時間

### Phase 6: 統合テストと検証 (推定: 8-10時間)

#### Task 6.1: 統合テスト - 単純な加算プログラム

- [ ] `tests/integration/test_simple_addition.py` の作成
- [ ] テストケース: `int a = 5; int b = 3; int c = a + b;`
- [ ] 変換後のコード検証
  - 型が `long long` に変換されているか
  - 定数が `n * 58659` になっているか
  - 加算がそのまま保持されているか
- [ ] 生成されたコードのコンパイルテスト
- [ ] 実行テスト (正しい結果が得られるか)
- **完了条件**: テストが成功し、変換されたコードが正しく動作する
- **依存**: Task 4.3
- **推定時間**: 2時間

#### Task 6.2: 統合テスト - 乗算・除算を含むプログラム

- [ ] `tests/integration/test_arithmetic.py` の作成
- [ ] テストケース: 四則演算を含むプログラム
- [ ] 変換後のコード検証
  - 乗算が `(m_enc * n_enc) / A` に変換されているか
  - 除算が `(m_enc * A) / n_enc` に変換されているか
- [ ] 生成されたコードのコンパイルテスト
- [ ] 実行テスト (数学的に正しい結果が得られるか)
- **完了条件**: テストが成功し、算術演算が正しく動作する
- **依存**: Task 4.3
- **推定時間**: 2.5時間

#### Task 6.3: 統合テスト - ユーザー定義関数

- [ ] `tests/integration/test_function.py` の作成
- [ ] テストケース: `int add(int a, int b) { return a + b; }`
- [ ] 変換後のコード検証
  - 関数パラメータの型が変換されているか
  - 戻り値の型が変換されているか
  - 関数呼び出しが正しく処理されているか
- [ ] 生成されたコードのコンパイルテスト
- [ ] 実行テスト
- **完了条件**: テストが成功し、ユーザー定義関数が正しく動作する
- **依存**: Task 4.3
- **推定時間**: 2時間

#### Task 6.4: 統合テスト - 比較演算

- [ ] `tests/integration/test_comparison.py` の作成
- [ ] テストケース: if文と比較演算を含むプログラム
- [ ] 変換後のコード検証
  - 比較演算が保持されているか
  - 制御フローが正しく動作するか
- [ ] 生成されたコードのコンパイルテスト
- [ ] 実行テスト
- **完了条件**: テストが成功し、比較演算が正しく動作する
- **依存**: Task 4.3
- **推定時間**: 1.5時間

#### Task 6.5: エラーケースのテスト

- [ ] プリプロセスエラーのテスト
- [ ] パースエラーのテスト
- [ ] サポート外構文のテスト (Phase 2機能)
  - ポインタ
  - 配列
  - ビット演算
- [ ] エラーメッセージの検証
- **完了条件**: エラーケースが適切に処理され、わかりやすいエラーメッセージが表示される
- **依存**: Task 4.3
- **推定時間**: 2時間

### Phase 7: 最適化とドキュメント (推定: 4-6時間)

#### Task 7.1: コード品質の改善

- [ ] 全コンポーネントのコードレビュー
- [ ] コメントとドキュメント文字列の追加
- [ ] 型ヒントの追加・改善
- [ ] コーディング規約の統一
- [ ] Lintツール (pylint, flake8) の実行と修正
- **完了条件**: コード品質が高く、保守性が向上している
- **依存**: Phase 6完了
- **推定時間**: 3時間

#### Task 7.3: 最終ドキュメントの整備

- [ ] `README.md` の最終更新
  - 機能説明
  - 制限事項 (Phase 1スコープ)
  - サンプル実行例
- [ ] `CONTRIBUTING.md` の作成 (オプション)
- [ ] `CHANGELOG.md` の作成
- [ ] ライセンスファイルの追加
- [ ] コードドキュメントの生成 (Sphinx等、オプション)
- **完了条件**: ドキュメントが完全に整備されている
- **依存**: Task 7.1
- **推定時間**: 2時間

### Phase 8: 最終検証とリリース準備 (推定: 2-3時間)

#### Task 8.1: Phase 1完了基準の確認

- [ ] 要件定義書のPhase 1完了基準をチェック
  - [ ] プリプロセッサが正常に動作する
  - [ ] パーサーがプリプロセス済みCコードをASTに変換できる
  - [ ] 整数型が `long long` に変換される
  - [ ] 整数定数が `n * A` にエンコードされる
  - [ ] 変数初期化式がエンコードされる
  - [ ] 加算・減算演算がそのまま保持される
  - [ ] 乗算が変換される
  - [ ] 除算が変換される
  - [ ] 比較演算がそのまま保持される
  - [ ] ユーザー定義関数のパラメータと戻り値の型が変換される
  - [ ] ヘルパー関数が出力コードに含まれる
  - [ ] 変換後のコードがコンパイル可能である
  - [ ] 全テストケースが成功する
- [ ] 不足している項目の対応
- **完了条件**: 全完了基準を満たしている
- **依存**: Phase 7完了
- **推定時間**: 1.5時間

#### Task 8.2: リリースノートの作成

- [ ] Phase 1の機能概要
- [ ] 実装された機能リスト
- [ ] 既知の制限事項
- [ ] Phase 2への展望
- [ ] 使用方法とサンプル
- **完了条件**: リリースノートが完成している
- **依存**: Task 8.1
- **推定時間**: 1時間

## 実装順序

### 並行実行可能なタスクグループ

**Group A (Phase 2)**: 相互依存なし、並行実行可能
- Task 2.1: HelperFunctionWriter
- Task 2.2: SymbolTable (ただし他の多くのタスクがこれに依存)

**Group B (Phase 3前半)**: SymbolTable完了後、並行実行可能
- Task 3.1, 3.2: TypeConverter
- Task 3.3, 3.4: ValueEncoder
- Task 3.5, 3.6, 3.7: OperationEncoder

**Group C (Phase 6)**: Pipeline完了後、並行実行可能
- Task 6.1: 統合テスト - 単純な加算
- Task 6.2: 統合テスト - 乗算・除算
- Task 6.3: 統合テスト - ユーザー定義関数
- Task 6.4: 統合テスト - 比較演算

### 推奨実装順序

1. **Phase 1 (準備)**: Task 1.1 → 1.2 → 1.3
2. **Phase 2 (基盤)**: Task 2.1 & 2.2 (並行) → 2.3 → 2.4
3. **Phase 3 (変換)**:
   - Task 3.1 → 3.2 (TypeConverter)
   - Task 3.3 → 3.4 (ValueEncoder)
   - Task 3.5 → 3.6 → 3.7 (OperationEncoder)
   - Task 3.8 (FunctionTransformer, TypeConverter完了後)
   - Task 3.9 (CheckInserter)
4. **Phase 4 (統合)**: Task 4.1 → 4.2 → 4.3
5. **Phase 5 (CLI)**: Task 5.1 → 5.2 → 5.3
6. **Phase 6 (検証)**: Task 6.1 & 6.2 & 6.3 & 6.4 (並行可能) → 6.5
7. **Phase 7 (最適化)**: Task 7.1 → 7.2 & 7.3 (並行可能)
8. **Phase 8 (最終)**: Task 8.1 → 8.2

### クリティカルパス

最も時間がかかる依存チェーン:
```
Task 1.1 → 1.2 → 2.2 → 3.1 → 3.2 → 3.8 → 4.2 → 4.3 → 5.1 → 6.1 → 7.1 → 8.1
推定: 約26-32時間
```

## リスクと対策

### 技術的リスク

1. **AST変換の複雑性**
   - **リスク**: pycparserのAST構造の理解不足により、変換が困難になる
   - **対策**: Task 1.2でpycparserの動作確認を徹底、examplesを参照
   - **対策**: 各変換コンポーネントで小さなASTフラグメントから始める

2. **型変換の複雑性**
   - **リスク**: 型情報の取得と変換が予想より複雑
   - **対策**: Task 3.1で基本型から始め、段階的に複雑化
   - **対策**: 十分なユニットテストでカバー

3. **演算子変換のバグ**
   - **リスク**: 乗算・除算の変換でASTノード構造が複雑になり、バグが発生
   - **対策**: Task 3.5で加算・減算から始め、Task 3.6で乗算・除算に進む
   - **対策**: 統合テスト (Task 6.2) で実際の計算結果を検証

4. **パイプライン統合の問題**
   - **リスク**: 各コンポーネントの統合時に予期しない問題が発生
   - **対策**: Task 4.3で段階的に統合、各ステップで中間結果を確認
   - **対策**: 詳細なログ出力で問題箇所を特定

### スケジュールリスク

1. **見積もりの不確実性**
   - **リスク**: 予想より実装に時間がかかる
   - **対策**: 各タスクを小さく分割し、早期に問題を検出
   - **対策**: Task 3.6 (乗算・除算) は特に注意が必要

2. **テストの不足**
   - **リスク**: 統合テストで多くのバグが見つかり、修正に時間がかかる
   - **対策**: Phase 3の各タスクで十分なユニットテストを作成
   - **対策**: Task 4.3で早期に統合テストを開始

## 注意事項

### 実装時の注意

1. **各タスクはコミット単位で完結させる**
   - タスク完了時は必ずコミット
   - コミットメッセージは明確に (例: "Task 2.1: Implement HelperFunctionWriter")

2. **テスト駆動開発 (TDD) を推奨**
   - 各コンポーネント実装前にテストを作成
   - テストが通るまで実装を繰り返す

3. **AST操作の注意点**
   - pycparserのASTは in-place で変更する
   - 変更前後の AST を `ast.show()` で確認
   - 不明点はpycparser/examplesを参照

4. **型ヒントの使用**
   - 全関数とメソッドに型ヒントを追加
   - `mypy` での型チェックを推奨

5. **エラーハンドリング**
   - 各コンポーネントで適切なエラーハンドリング
   - わかりやすいエラーメッセージを提供

6. **ドキュメント**
   - 各クラスとメソッドにdocstringを追加
   - 複雑なロジックにはコメントを追加

### 品質チェック

各Phaseの完了時に以下をチェック:
- [ ] 全ユニットテストが成功
- [ ] コードがlintを通る (pylint, flake8)
- [ ] 型チェックが通る (mypy)
- [ ] ドキュメントが整備されている

### 問題発生時の対応

- 技術的な問題: pycparserのexamplesとドキュメントを参照
- 実装上の疑問: 設計書を再確認、不明点は明確化してから実装
- テスト失敗: 小さな単位でデバッグ、AST可視化を活用
- スケジュール遅延: 並行実行可能なタスクを特定し、効率化

## 実装開始ガイド

### 開始前の準備

1. このタスクリストを熟読し、全体像を把握してください
2. 要件定義書 (`.tmp/requirements.md`) と設計書 (`.tmp/design.md`) を再確認
3. 開発環境のセットアップ (Task 1.1, 1.2) から開始

### タスク実行の流れ

1. **タスク開始時**:
   - TodoWriteでタスクを `in_progress` に更新
   - タスクの完了条件を確認
   - 必要なファイルとディレクトリを作成

2. **実装中**:
   - テスト駆動開発 (TDD) を推奨
   - 小さな単位で動作確認
   - ASTの変更は `ast.show()` で可視化

3. **タスク完了時**:
   - 完了条件を全て満たしているか確認
   - ユニットテストが全て成功しているか確認
   - コードをコミット
   - TodoWriteでタスクを `completed` に更新

4. **問題発生時**:
   - 問題の詳細を記録
   - 設計書やpycparserドキュメントを参照
   - 必要に応じて相談してください

### 最初のタスク

**Task 1.1: プロジェクト構造の作成** から始めてください。

```bash
# プロジェクト構造の例
mkdir -p src/an_transformer
mkdir -p tests/integration
mkdir -p examples
touch src/an_transformer/__init__.py
touch setup.py
```

### マイルストーン

- **Milestone 1** (Phase 2完了): 基盤コンポーネント完成 → 約10時間
- **Milestone 2** (Phase 3完了): AST変換完成 → 約26時間
- **Milestone 3** (Phase 5完了): CLI完成 → 約33時間
- **Milestone 4** (Phase 6完了): 統合テスト完成 → 約43時間
- **Milestone 5** (Phase 8完了): Phase 1 MVP完成 → 約50時間

### 質問や不明点

実装中に質問や不明点がある場合は、速やかに相談してください。特に以下の点は重要です:

- AST変換の具体的な実装方法
- 型変換の詳細
- エラーケースの処理方法
- テストケースの設計

頑張ってください！
