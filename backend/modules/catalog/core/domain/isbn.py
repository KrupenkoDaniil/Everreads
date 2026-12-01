def normalize_isbn(value: str) -> str:
    number = "".join(character for character in value.upper() if character != "-" and not character.isspace())
    if len(number) == 10 and number[:9].isascii() and number[:9].isdigit() and number[-1] in "0123456789X":
        digits = [int(digit) for digit in number[:9]] + [10 if number[-1] == "X" else int(number[-1])]
        if sum(weight * digit for weight, digit in zip(range(10, 0, -1), digits)) % 11 == 0:
            prefix = "978" + number[:9]
            return prefix + str(_isbn13_check_digit(prefix))
    elif len(number) == 13 and number.isascii() and number.isdigit() and number.startswith(("978", "979")):
        if int(number[-1]) == _isbn13_check_digit(number[:-1]):
            return number
    raise ValueError("Введите действительный ISBN-10 или ISBN-13 с правильной контрольной цифрой.")


def isbn10_equivalent(isbn: str) -> str | None:
    if not isbn.startswith("978"):
        return None
    prefix = isbn[3:-1]
    check_digit = -sum(weight * int(digit) for weight, digit in zip(range(10, 1, -1), prefix)) % 11
    return prefix + ("X" if check_digit == 10 else str(check_digit))


def _isbn13_check_digit(prefix: str) -> int:
    return -sum(int(digit) * (1 if index % 2 == 0 else 3) for index, digit in enumerate(prefix)) % 10
