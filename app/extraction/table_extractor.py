from dataclasses import dataclass


@dataclass
class LineItem:
    description: str
    quantity: float
    unit_price: float
    amount: float


class TableExtractor:

    HEADERS = ["description", "quantity", "unit price", "amount"]

    def extract(self, page) -> list[LineItem]:
        items = []

        for table in page.find_tables().tables:
            rows = [[self._clean(cell) for cell in row] for row in table.extract()]
            rows = self._drop_empty_columns(rows)

            # Skip tables that are not invoice line items
            if not rows or [cell.lower() for cell in rows[0]] != self.HEADERS:
                continue

            for description, quantity, unit_price, amount in rows[1:]:
                if not description:
                    continue

                items.append(
                    LineItem(
                        description=description,
                        quantity=self._number(quantity),
                        unit_price=self._number(unit_price),
                        amount=self._number(amount),
                    )
                )

        return items

    @staticmethod
    def _drop_empty_columns(rows: list) -> list:
        # PyMuPDF can add blank columns, for example in one-item tables
        columns = [column for column in zip(*rows) if any(column)]
        return [list(row) for row in zip(*columns)]

    @staticmethod
    def _clean(cell) -> str:
        return " ".join((cell or "").split())

    @staticmethod
    def _number(value: str) -> float:
        return float(value.replace(",", ""))