"""
Модуль для математических вычислений с поддержкой тригонометрии, корней, дробей и выбора режима (градусы/радианы).
"""

import re
from math import pi

from langchain_core.tools import tool
from sympy import cos, sin, tan
from sympy import pi as sym_pi

from app.core.logger import get_logger
from app.utils.text.number_to_words_ru import textify_result

# --- Настройка логирования ---
log = get_logger(__name__)


def trig_replace(match, use_degrees: bool = True) -> str:
    """
    Обрабатывает тригонометрические функции, преобразуя аргументы в нужную систему.

    Args:
        match: Регулярное выражение с группами (функция, аргумент).
        use_degrees: Если True — аргументы в градусах, иначе — в радианах.

    Returns:
        Строка с подставленным выражением.
    """
    func = match.group(1).lower()
    arg = match.group(2)

    if use_degrees:
        # Переводим градусы в радианы: x → x * pi / 180
        rad_arg = f"({arg}) * {sym_pi} / 180"
    else:
        # Оставляем как есть (радианы)
        rad_arg = f"({arg})"

    if func == "sin":
        return str(sin(rad_arg))
    if func == "cos":
        return str(cos(rad_arg))
    if func == "tan":
        return str(tan(rad_arg))
    if func == "ctg":
        return str(1 / tan(rad_arg))
    return "0"


def calculator(expression: str) -> str:
    """
    Выполняет математические вычисления с поддержкой дробей, корней, тригонометрии и выбора режима.

    Поддерживает:
      - sin, cos, tan, ctg
      - sqrt(x), √x
      - Дроби: 1/3, (2+1)/(4-2)
      - Упрощение выражений
      - pi, π, пи → число π (или 180° в градусном режиме)
      - Режимы: автоматическое определение по суффиксам '°' или 'rad'

    Примеры:
      - sin(30) градусов
      - sin(90) → 1         # по умолчанию градусы
      - sin(pi/2 rad) → 1   # явное указание радиан
      - cos(180°) → -1      # явное указание градусов

    Args:
        expression: Математическое выражение.

    Returns:
        Упрощённый результат в символьной форме.
    """
    log.info(f"calculator tool: Получено выражение '{expression}'")

    try:
        import sympy as sp
        from sympy import simplify, sympify

        expr = expression.strip()

        # Определяем режим: если есть 'rad', 'radian', 'рад' или 'pi' без ° — считаем радианами
        # Если есть '°', 'deg', 'град' — градусы
        use_degrees = True

        if re.search(r"\b(rad|радиан|рад|pi|пи)\b", expr, re.IGNORECASE):
            use_degrees = False
            expr = re.sub(r"\s*(rad|радиан|рад)\b", "", expr, flags=re.IGNORECASE)

        if "°" in expr or re.search(r"\b(deg|град)\b", expr, re.IGNORECASE):
            use_degrees = True
            expr = re.sub(r"°|\s*(deg|град)\b", "", expr, flags=re.IGNORECASE)

        # Заменяем π, pi, пи на символ π
        expr = re.sub(r"pi\(\)|pi|π|пи", str(pi), expr, flags=re.IGNORECASE)

        # Заменяем √x → sqrt(x), учитываем отсутствие скобок
        expr = re.sub(r"√\s*", "sqrt(", expr)
        expr = re.sub(r"sqrt(?=\s*[^()])", r"sqrt(", expr)

        # Преобразуем степени: x^y → x**y
        expr = re.sub(r"(?<!\*)\^(?!\*)", "**", expr)

        # Обработка тригонометрических функций с учётом режима
        trig_pattern = r"\b(sin|cos|tan|ctg)\s*\(\s*([^)]+)\s*\)"
        expr = re.sub(
            trig_pattern,
            lambda m: trig_replace(m, use_degrees=use_degrees),
            expr,
            flags=re.IGNORECASE,
        )

        # Закрытие открытых скобок (простая эвристика)
        open_parens = expr.count("(") - expr.count(")")
        expr += ")" * open_parens

        # Парсим и упрощаем выражение
        result_expr = sympify(expr, evaluate=True)
        simplified = simplify(result_expr)

        # Численное приближение
        try:
            float_result = float(simplified.evalf())
            if abs(float_result) == float("inf"):
                numeric_str = "infinity"
            elif simplified is sp.nan:
                numeric_str = "nan"
            else:
                numeric_str = f"{round(float_result, 4):.4f}"
        except Exception:
            numeric_str = "error"

        # Коррекция: значения близкие к нулю → 0.0000
        if numeric_str != "error" and abs(float(simplified.evalf())) < 1e-10:
            numeric_str = "0.0000"

        str_result = str(simplified).replace("sqrt", "sqrt")

        # Логирование (только ASCII)
        log.info(
            f"Mode: {'degrees' if use_degrees else 'radians'} | "
            f"Input: {expression} -> "
            f"Result: {str_result} ~= {numeric_str}"
        )
        return f"Result: {str_result} ~ {numeric_str}"
    except Exception as e:
        log.error(f"Error in calculator for expression '{expression}': {e}")
        return "error"

@tool
def math_tool(expression: str, **kwargs) -> tuple[str, bool]:
    """
    Выполняет математические вычисления.

    Обязательно используйте этот инструмент при любых числах или запросах вроде
    'синус', 'косинус', 'тангенс', 'котангенс', 'логарифм', 'плюс', 'минус', 'сколько', 'умножить'. Даже для простых задач.

    Для вычисления десятичного логарифма ЗАПРЕЩЕНО использовать log10(x). Вместо этого переводите выражение в формат log(x)/log(10) или log(x, 10)

    Example: 'cos(pi/2)' for cosine of half pi.
    degree - не использовать!

    Args:
        expression (str): Математическое выражение (например, '2+2', 'sqrt(9)').

    Returns:
        str: Результат в виде текста (например, «четыре»).
    """
    log.info(f"Инструмент вызван: calculate_math_expression с выражением '{expression}'")
    try:
        result = calculator(expression)
        log.debug(f"Результат калькулятора: {result}")
        final_text = textify_result(result)
        log.info(f"Текст для TTS: {final_text}")
        return final_text, True
    except Exception as e:
        log.error(f"Ошибка в calculate_math_expression: {e}")
        return "Ошибка при вычислении", False
