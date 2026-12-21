class PredicateNormalizer:
    @staticmethod
    def __normalize_expression(guard_expr: str, text_vars: list[str]) -> str:
        OPERATORS = {">=", "<=", "!=", "=", ">", "<"}
        expr = guard_expr.strip()
        if not expr:
            return expr

        for op in sorted(OPERATORS, key=len, reverse=True):  # longest first (>=, <=, !=)
            if op in expr:
                lhs, rhs = expr.split(op, 1)
                lhs = lhs.strip()
                rhs = rhs.strip()

                if op == "=":
                    op = "=="

                # If LHS is textual, adjust
                if lhs in text_vars:
                    # quote RHS if not already quoted
                    if not (rhs.startswith('"') and rhs.endswith('"')):
                        rhs = f'"{rhs}"'

                return f'{lhs}{op}{rhs}'

        raise ValueError(f"no operator found in guard expression {guard_expr}")

    @staticmethod
    def normalize(guard: str, txt_variable_names: list[str]) -> str:
        expressions = [expr.strip() for expr in guard.split("&")]
        normalized_parts = [PredicateNormalizer.__normalize_expression(expr, txt_variable_names) for expr in expressions]
        return " and ".join(normalized_parts)
