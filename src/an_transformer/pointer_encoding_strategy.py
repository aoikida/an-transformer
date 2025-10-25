"""ポインタ値エンコード戦略の定義

Phase 2: ポインタが指す値のみ保護（ポインタ値自体は保護しない）
Phase 3: ポインタ値自体も保護

ポインタ値の破損は Silent Data Corruption (SDC) の原因になるため、
Phase 3ではポインタ値を __int128 でエンコードして保護する。
"""

from enum import Enum
from typing import Set


class PointerEncodingStrategy(Enum):
    """ポインタエンコード戦略"""

    NONE = "none"
    """Phase 2: ポインタ値をエンコードしない（デフォルト）
    - ポインタが指す値のみ保護
    - 低オーバーヘッド（約3.6×）
    - ポインタ値自体の破損は検出不可
    """

    ALL = "all"
    """Phase 3完全版: すべてのポインタをエンコード
    - 最大限のエラー検出能力
    - 高オーバーヘッド（約10-15×）
    - 実験・評価用
    """

    SELECTIVE = "selective"
    """Phase 3推奨: 選択的にエンコード
    - ローカル変数とパラメータのポインタのみエンコード
    - バランスの取れたオーバーヘッド（約5-7×）
    - 実用的な設定
    """

    @classmethod
    def from_string(cls, value: str) -> "PointerEncodingStrategy":
        """文字列から対応するPointerEncodingStrategyを取得

        Args:
            value: 'none', 'all', または 'selective'

        Returns:
            対応するPointerEncodingStrategy

        Raises:
            ValueError: 無効な値が渡された場合
        """
        value_lower = value.lower()
        if value_lower == "none":
            return cls.NONE
        elif value_lower == "all":
            return cls.ALL
        elif value_lower == "selective":
            return cls.SELECTIVE
        else:
            raise ValueError(
                f"Invalid pointer encoding strategy: {value}. "
                f"Must be 'none', 'all', or 'selective'."
            )


class PointerCategory(Enum):
    """ポインタのカテゴリ"""

    LOCAL = "local"
    """ローカル変数へのポインタ
    例: 関数内で宣言された int *p;
    """

    PARAMETER = "parameter"
    """関数引数のポインタ
    例: void func(int *p)
    """

    GLOBAL = "global"
    """グローバル変数へのポインタ
    例: グローバルスコープの int *global_ptr;
    """

    FUNCTION_POINTER = "func_ptr"
    """関数ポインタ
    例: int (*func_ptr)(int, int);
    """

    VOID_POINTER = "void_ptr"
    """void ポインタ
    例: void *ptr;
    """

    ARRAY_POINTER = "array_ptr"
    """配列として使われるポインタ
    例: int *arr = malloc(10 * sizeof(int));
    """

    STRUCT_POINTER = "struct_ptr"
    """構造体ポインタ
    例: struct Node *node;
    """

    EXTERNAL_INTERFACE = "external"
    """外部関数とのインターフェース
    例: 標準ライブラリ関数の引数
    """


class PointerEncodingConfig:
    """ポインタエンコード設定"""

    def __init__(self, strategy: PointerEncodingStrategy):
        """
        初期化

        Args:
            strategy: エンコード戦略
        """
        self.strategy = strategy
        self.encoded_categories: Set[PointerCategory] = set()

        # デフォルトの設定を適用
        if strategy == PointerEncodingStrategy.NONE:
            # Phase 2: 何もエンコードしない
            pass
        elif strategy == PointerEncodingStrategy.ALL:
            # Phase 3完全版: すべてエンコード（実験用）
            self.encoded_categories = set(PointerCategory)
        elif strategy == PointerEncodingStrategy.SELECTIVE:
            # Phase 3推奨: 安全かつ実用的な組み合わせ
            # ローカル変数とパラメータのポインタのみエンコード
            self.encoded_categories = {
                PointerCategory.LOCAL,
                PointerCategory.PARAMETER,
                PointerCategory.STRUCT_POINTER,
            }

    def should_encode_pointer(self, category: PointerCategory) -> bool:
        """指定されたカテゴリのポインタをエンコードすべきか

        Args:
            category: ポインタカテゴリ

        Returns:
            エンコードすべき場合True
        """
        return category in self.encoded_categories

    def enable_category(self, category: PointerCategory):
        """カテゴリを有効化

        Args:
            category: 有効化するカテゴリ
        """
        self.encoded_categories.add(category)

    def disable_category(self, category: PointerCategory):
        """カテゴリを無効化

        Args:
            category: 無効化するカテゴリ
        """
        self.encoded_categories.discard(category)

    def is_phase3_enabled(self) -> bool:
        """Phase 3が有効か（何らかのポインタをエンコードするか）

        Returns:
            Phase 3が有効な場合True
        """
        return self.strategy != PointerEncodingStrategy.NONE
