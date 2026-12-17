# infrastructure/csv_reader_utils.py

from datetime import date, datetime
from decimal import Decimal


class CsvReaderUtils:
    @staticmethod
    def to_required_str(value: object) -> str:
        text = str(value).strip()
        if not text:
            raise ValueError("Expected non-empty string value.")
        return text

    @staticmethod
    def to_optional_str(value: object) -> str | None:
        if value is None:
            return None

        text = str(value).strip()
        if not text or text == "--":
            return None

        return text

    @staticmethod
    def parse_decimal(value: object) -> Decimal:
        text = CsvReaderUtils.to_required_str(value)

        text = text.replace(",", "")
        text = text.replace("$", "")

        if text.startswith("(") and text.endswith(")"):
            text = "-" + text[1:-1]

        return Decimal(text)

    @staticmethod
    def get_required(row: dict[str, object], *keys: str) -> object:
        for key in keys:
            if key in row:
                value = row[key]
                if value is not None and str(value).strip():
                    return value

        raise KeyError(f"Missing required column. Expected one of: {keys}")

    @staticmethod
    def get_optional(row: dict[str, object], *keys: str) -> object | None:
        for key in keys:
            if key in row:
                return row[key]

        return None


    @staticmethod
    def parse_amount(value: object | str) -> Decimal:
        """
        Handles common bank amount formats:
            123.45
            -123.45
            1,234.56
            (123.45)
        """

        text = str(value).strip()

        text = text.replace(",", "")

        if text.startswith("(") and text.endswith(")"):
            text = "-" + text[1:-1]

        return Decimal(text)


class MultiFormatDateParser:
    SUPPORTED_FORMATS = (
        "%m/%d/%Y",
        "%m-%d-%y",
        "%Y-%m-%d",
        "%d-%b-%Y",
        "%d-%b-%y",
        "%b %d, %Y",
    )

    @classmethod
    def parse(cls, value: object) -> date:
        text = str(value).strip()

        if not text:
            raise ValueError("Expected non-empty date value.")

        for fmt in cls.SUPPORTED_FORMATS:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue

        raise ValueError(f"Unsupported date format: {text!r}")
