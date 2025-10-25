"""チェックモードの定義

Immediate Mode: チェック箇所で即座にan_assert()を実行
- 各チェックポイントでモジュロ演算を実行
- 高いオーバーヘッド
- 即座にエラーを検出

Accumulation Mode: 関数内でエラーを蓄積し、関数の最後に1回チェック
- チェックポイントでは軽量な加算操作のみ
- 約56%のオーバーヘッド削減（論文より）
- AN-encodingのエラー伝播特性を活用
"""

from enum import Enum


class CheckMode(Enum):
    """AN-Encodingのチェック実行モード"""

    IMMEDIATE = "immediate"
    """Immediate Mode: 即座にan_assert()を実行"""

    ACCUMULATION = "accumulation"
    """Accumulation Mode: アキュムレータに蓄積し、関数の最後にチェック"""

    @classmethod
    def from_string(cls, value: str) -> "CheckMode":
        """文字列から対応するCheckModeを取得

        Args:
            value: 'immediate' または 'accumulation'

        Returns:
            対応するCheckMode

        Raises:
            ValueError: 無効な値が渡された場合
        """
        value_lower = value.lower()
        if value_lower == "immediate":
            return cls.IMMEDIATE
        elif value_lower == "accumulation":
            return cls.ACCUMULATION
        else:
            raise ValueError(
                f"Invalid check mode: {value}. Must be 'immediate' or 'accumulation'."
            )
