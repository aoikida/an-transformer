"""チェック挿入戦略の定義

Configuration A: すべてのロード後とストア前にチェックを挿入
- 最大限のエラー検出能力
- 高いオーバーヘッド（9.9x）
- 頻繁なモジュロ演算によるパフォーマンス低下

Configuration B: ストア前のみチェックを挿入
- エラー伝播特性を活用
- 約30%のオーバーヘッド削減
- メモリ書き込み前の最終チェックに重点
"""

from enum import Enum


class CheckStrategy(Enum):
    """AN-Encodingのチェック挿入戦略"""

    CONFIG_A = "A"
    """Configuration A: ロード後とストア前の両方にチェック挿入"""

    CONFIG_B = "B"
    """Configuration B: ストア前のみチェック挿入"""

    @classmethod
    def from_string(cls, value: str) -> "CheckStrategy":
        """文字列から対応するCheckStrategyを取得

        Args:
            value: 'A' または 'B'

        Returns:
            対応するCheckStrategy

        Raises:
            ValueError: 無効な値が渡された場合
        """
        value_upper = value.upper()
        if value_upper == "A":
            return cls.CONFIG_A
        elif value_upper == "B":
            return cls.CONFIG_B
        else:
            raise ValueError(
                f"Invalid check strategy: {value}. Must be 'A' or 'B'."
            )
