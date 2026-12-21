class UpdateNormalizer:
    @staticmethod
    def __split_top_level_plus(update: str) -> list[str]:
        parts = []
        current = ""
        paren_level = 0

        for char in update:
            if char == "(":
                paren_level += 1
            elif char == ")":
                paren_level -= 1

            # Only split on '+' if not inside parentheses
            if char == "+" and paren_level == 0:
                parts.append(current.strip())
                current = ""
            else:
                current += char

        if current:
            parts.append(current.strip())

        return parts

    # TODO: add more allowed
    @staticmethod
    def normalize(prob_updates: str,
                  txt_var_names: list[str]) -> tuple[list[float], list[list[tuple[str, str]]]]:
        if prob_updates.strip() == "":
            return [1.0], [[("", "")]]

        probs = []
        updates = []
        prob_updates = UpdateNormalizer.__split_top_level_plus(prob_updates)
        for prob_update in prob_updates:
            prob_update = prob_update.strip()
            if ":" not in prob_update:
                probs.append(1)
                updates.append(prob_update)
                continue

            prob, update = prob_update.split(":")
            prob = float(prob)

            update_split = []
            statements = update.strip().split("&")
            for statement in statements:
                statement = statement.strip().removeprefix("(").removesuffix(")")
                if statement == "true":
                    update_split.append(("", ""))
                    continue

                lhs, rhs = statement.split("=")
                lhs = lhs.replace("'", "").strip()
                rhs = rhs.strip()

                if lhs in txt_var_names:
                    rhs = f'"{rhs}"'
                update_split.append((lhs, rhs))

            probs.append(prob)
            updates.append(update_split)
        return probs, updates



