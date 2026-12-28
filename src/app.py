#  SPDX-License-Identifier: MIT
#  Copyright (c) 2025 by Tomoya Konishi
#  All rights reserved.
#
#  License:
#  This program is permitted under the principle of "NO WARRANTY" and
#  "NO RESPONSIBILITY". The author shall not be liable for any event
#  arising in any way out of the use of these resources.
#
#  Redistribution in source and binary forms, with or without
#  modification, is also permitted provided that the above copyright
#  notice, disclaimer and this condition are retained.

import ast

import streamlit as st
import sympy as sp
from spb import plot

# https://home.hirosaki-u.ac.jp/relativity/理工系の数学b/sympy-で理工系の数学b/sympy-でテイラー展開・オイラーの公式/
# https://watlab-blog.com/2020/05/05/sympy-taylor-series/

def main():
    st.set_page_config(
        page_title="テイラー展開の可視化",
        page_icon=":chart_with_upwards_trend:",
        layout="wide",
        initial_sidebar_state="auto",
        menu_items={
            'About': "## テーラー展開の可視化📈\n"
                     "Copyright (c) 2025-2026 by Tomoya Konishi. All rights reserved."
        }
    )

    st.title("テイラー展開の可視化")

    fx = st.sidebar.text_input(
        "関数 $f(x) = $",
        "x * cos(x)",
        help=(
            "使用できる変数: `x`\n\n"
            f"使用できる関数: {', '.join(SAFE_FUNCTIONS)}\n\n"
            "使用できる演算子: `+`, `-`, `*`, `/`, `^`, `**`\n\n"
            "例: `sin(x) + x^2`"
        ),
    )
    n = st.sidebar.number_input("テイラー展開の次数 $n = $", min_value=1, max_value=20, value=5, step=1)
    a_input = st.sidebar.number_input("展開中心 $a$ = ", value=0.0, step=0.1)
    a = sp.Rational(str(a_input))
    round_coefficients = st.sidebar.checkbox(
        "展開式の係数を四捨五入して表示",
        value=True,
        disabled=(a == 0),
    )

    sp.init_printing(order="rev-lex")
    x = sp.Symbol("x")
    try:
        expr = parse_expression(fx, x)
    except (ValueError, ZeroDivisionError, OverflowError) as error:
        st.error(f"関数を解釈できません: {error}")
        st.stop()
    try:
        center_value = expr.subs(x, a)
    except (ValueError, TypeError, ZeroDivisionError, OverflowError) as error:
        st.error(f"展開中心で関数を評価できません: {error}")
        st.stop()
    if center_value.is_finite is False or center_value.has(sp.zoo, sp.oo, -sp.oo, sp.nan):
        st.error(f"展開中心 a={a} で関数が定義されていないため、テイラー展開できません。")
        st.stop()
    try:
        is_analytic = expr.is_meromorphic(x, a)
    except (NotImplementedError, ValueError, TypeError):
        is_analytic = None
    if is_analytic is False:
        st.error(f"展開中心 a={a} の近傍で関数が解析的でないため、テイラー展開できません。")
        st.stop()
    try:
        taylor = expr.series(x, a, n + 1)
    except (NotImplementedError, ValueError, TypeError, OverflowError, sp.PoleError) as error:
        st.error(f"テイラー展開を計算できません: {error}")
        st.stop()

    st.write("もとの関数:　$f(x)=" + sp.latex(expr) + "$")
    if a != 0 and round_coefficients:
        rounded_taylor = round_expr(taylor, 3)
        st.write("テイラー展開: $\\displaystyle\\bar{f}(x)=" + sp.latex(rounded_taylor) + "$")
        st.warning("展開中心が $a\\ne0$ の場合、係数を四捨五入しています。", icon="⚠️")
    else:
        st.write("テイラー展開: $\\displaystyle\\bar{f}(x)=" + sp.latex(taylor) + "$")

    try:
        p = plot(
            (expr, f"${sp.latex(expr)}$"),
            (taylor.removeO(), "Taylor"),
            (x, -10, 10),
            markers=[{'args': [a, expr.subs({x: a}), 'ro'], 'ms': 5}],
            ylim=(-10, 10),
            show=False
        )
    except (NotImplementedError, ValueError, TypeError, ZeroDivisionError, OverflowError) as error:
        st.error(f"グラフを描画できません: {error}")
        st.stop()
    st.pyplot(p.fig)


def round_expr(expr, num_digits):
    """
    Rounds all numerical terms in a SymPy expression to a specified number of digits.
    """
    return expr.xreplace({n: round(n, num_digits) for n in expr.atoms(sp.Number)})


SAFE_FUNCTIONS = {
    name: getattr(sp, name)
    for name in (
        "Abs",
        "acos",
        "asin",
        "atan",
        "cos",
        "cosh",
        "exp",
        "log",
        "sin",
        "sinh",
        "sqrt",
        "tan",
        "tanh",
    )
}

MAX_EXPRESSION_LENGTH = 200
MAX_AST_NODES = 100
MAX_POWER = 100


def parse_expression(source, x):
    """Parse an arithmetic expression without evaluating arbitrary Python code."""
    if len(source) > MAX_EXPRESSION_LENGTH:
        raise ValueError(f"関数が長すぎます（最大 {MAX_EXPRESSION_LENGTH} 文字）。")

    try:
        tree = ast.parse(source.replace("^", "**"), mode="eval")
    except (SyntaxError, RecursionError) as error:
        raise ValueError("構文が正しくありません。") from error
    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        raise ValueError(f"関数が複雑すぎます（最大 {MAX_AST_NODES} ノード）。")

    def convert(node):
        if isinstance(node, ast.Expression):
            return convert(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return sp.Integer(node.value) if isinstance(node.value, int) else sp.Float(node.value)
        if isinstance(node, ast.Name):
            if node.id == "x":
                return x
            raise ValueError(f"使用できない名前です: {node.id}")
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = convert(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left = convert(node.left)
            right = convert(node.right)
            if isinstance(node.op, ast.Pow):
                if right.is_number is not True:
                    raise ValueError("べき指数には数値を指定してください。")
                if right.is_finite is False or abs(right) > MAX_POWER:
                    raise ValueError(f"べき指数の絶対値は {MAX_POWER} 以下にしてください。")
                return left ** right
            operators = {
                ast.Add: lambda: left + right,
                ast.Sub: lambda: left - right,
                ast.Mult: lambda: left * right,
                ast.Div: lambda: left / right,
            }
            for operator, operation in operators.items():
                if isinstance(node.op, operator):
                    return operation()
            raise ValueError("使用できない演算子です。")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            function = SAFE_FUNCTIONS.get(node.func.id)
            if function is None or node.keywords:
                raise ValueError("使用できない関数呼び出しです。")
            try:
                return function(*(convert(argument) for argument in node.args))
            except TypeError as error:
                raise ValueError("関数の引数が正しくありません。") from error
        raise ValueError("使用できない式です。")

    expression = convert(tree)
    if not isinstance(expression, sp.Expr):
        raise ValueError("関数には引数を指定してください。")
    if expression.free_symbols - {x}:
        raise ValueError("使用できる変数は x のみです。")
    return expression

if __name__ == "__main__":
    main()