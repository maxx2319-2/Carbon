import re
import json
from types import SimpleNamespace
from decimal import Decimal
import math
import sympy
import numpy as np
from matplotlib.figure import Figure
from scipy.optimize import curve_fit


from path import resource_path

with open(resource_path("config.json")) as f:
    config = json.load(f, object_hook=lambda d: SimpleNamespace(**d))




FUNCTIONS = {
    "Ln": math.log,
    "Log": math.log10,
    "Exp": math.exp,
    "Sin": lambda x : math.sin(math.radians(x)),
    "Cos": lambda x : math.cos(math.radians(x)),
    "Tan": lambda x : math.tan(math.radians(x)),
    "ArcSin": lambda x : math.degrees(math.asin(x)),
    "ArcCos": lambda x : math.degrees(math.acos(x)),
    "ArcTan": lambda x : math.degrees(math.atan(x)),
    "Sinh": math.sinh,
    "Cosh": math.cosh,
    "Tanh": math.tanh,
    "ArcSinh": math.asinh,
    "ArcCosh": math.acosh,
    "ArcTanh": math.atanh,
    "Cbrt": math.cbrt,
    "Abs": math.fabs,
    "Floor": math.floor,
    "Ceil": math.ceil,
    "Round": lambda x, n=0: round(x, int(n)),
    "Degrees": math.degrees,
    "Radians": math.radians,
    "Gamma": math.gamma,
    "Erf": math.erf,
}


def is_positive(x):
    if x > 0 or x == 0:
        return True
    elif x < 0:
        return False


def comparison(input):
    expr = input.replace(" ", "")
    a = ""
    com = ""
    b = ""
    i = 0
    for char in expr:
        if char.isdigit() or char == ".":
            if i == 0:
                a += char

            if i == 1:
                b += char
        else:
            com += char
            if i == 0:
                i += 1

    a = int(a)
    b = int(b)

    match com:
        case "==":
            if a == b:
                return True
            else:
                return False

        case ">":
            if a > b:
                return True
            else:
                return False

        case "<":
            if a < b:
                return True
            else:
                return False

        case ">=":
            if a >= b:
                return True
            else:
                return False

        case "<=":
            if a <= b:
                return True
            else:
                return False

        case _:
            raise ValueError("error not valid comparitor")


def is_even(x):
    if x % 2:
        return False
    else:
        return True


def split_on_delimiters(text, delimiters):
    delimiters = sorted(delimiters, key=len, reverse=True)
    pattern = "|".join(re.escape(d) for d in delimiters)
    chunks = re.split(f"({pattern})", text)
    return [c for c in chunks if c != ""]


def count_sig_figs(part):
    m = re.match(r"[\s(]*(-?\d+\.?\d*(?:[eE][+-]?\d+)?)", str(part))
    if not m:
        raise ValueError(f"Invalid number: {part!r}")
    s = str(Decimal(m.group(1))).replace(".", "").replace("-", "")
    return max(len(s.lstrip("0")), 1)


def min_sig_figs(inputs):
    counts = []
    for p in inputs:
        try:
            counts.append(count_sig_figs(p))
        except ValueError:
            pass
    return min(counts) if counts else None



def significant_figures(x, inputs):
    if x == 0:
        return 0
    n = min_sig_figs(inputs) or config.rounding_decimals
    decimals = n - 1 - math.floor(math.log10(abs(x)))
    result = round(x, decimals)
    return int(result) if decimals <= 0 else result


def format_significant_figures(x, inputs):
    n = min_sig_figs(inputs) or config.rounding_decimals
    decimals = n - 1 - math.floor(math.log10(abs(x))) if x else 0
    return f"{round(x, decimals):.{max(decimals, 0)}f}"


def round_pH(x, inputs):
    n = min_sig_figs(inputs) or config.rounding_decimals
    return f"{x:.{n}f}"




class FunctionPlot:
    def __init__(self,exprs, start =-10,end=10, x_unit = None, y_unit = None, var = "x"):
        x = sympy.Symbol(var)
        for expr in exprs:
            if expr.free_symbols - {x}:
                raise ValueError(f"Funktionerne kan kun bruge {var} som variabel")

        self.functions = [{"js":sympy.jscode(expr.subs(x, sympy.Symbol("x"))),"label" : sympy.latex(expr)} for expr in exprs]
        self.start = start
        self.end = end
        self.x_unit = x_unit
        self.y_unit = y_unit
        self.var = var



class SurfacePlot:
    def __init__(self,exprs, start, end, second = "y"):
        x, y = sympy.Symbol("x"), sympy.Symbol(second)
        if any(expr.free_symbols - {x,y} for expr in exprs):
            raise ValueError(f"3D-grafer kan kun bruge x og {second}, og ingen enheder")
        xs, ys = np.meshgrid(np.linspace(start,end,41), np.linspace(start,end,41))
        self.surfaces = []
        for expr in exprs:
            with np.errstate(all = "ignore"):
                zs = np.broadcast_to(sympy.lambdify((x,y),expr)(xs, ys), xs.shape).astype(float)
            self.surfaces.append({"z": [[float(f"{z:.5g}") if np.isfinite(z) else None for z in row] for row in zs], "label": sympy.latex(expr)})
        self.start = start
        self.end = end
        self.var = second





def regretion(f,freturn,params,xs,ys,p0 = None, x_unit = "", y_unit = "", param_units = None):
    fit = {}
    popt, pcov = curve_fit(f,xs,ys,p0 = p0,maxfev = 100000)
    for i,part in enumerate(params): fit[part] = popt[i]
    result = freturn.subs(fit)
    rounded = result.xreplace({n: sympy.Float(n, 4) for n in result.atoms(sympy.Float)})
    residuals = np.array(ys) - f(np.array(xs), *popt)
    rmse = np.sqrt(np.mean(residuals**2))
    r2 = 1 - np.sum(residuals**2) / np.sum((np.array(ys) - np.mean(ys))**2)


    fig = Figure(figsize=(5, 4), layout="constrained")
    fig.patch.set_facecolor("#404040")
    ax = fig.add_subplot(111)
    ax.set_facecolor("#323232")

    line_x = np.linspace(min(xs), max(xs), 400)
    if param_units is None:
        lines = [f"$y = {sympy.latex(rounded)}$"]
    else:
        lines = [f"$y = {sympy.latex(freturn)}$"] + [f"${sympy.latex(p)} = {fit[p]:.4g}$ {param_units[p]}" for p in params]
    label = "\n".join(lines + [f"$R^2 = {r2:.4f}$", f"RMSE = {rmse:.4g} {y_unit}"])
    ax.plot(line_x, f(line_x, *popt), color="#00d9ff", linewidth=2.2, label=label)
    ax.scatter(xs, ys, color="#ffffff", s=30, zorder=5)

    legend = ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, fontsize="small")
    for text in legend.get_texts():
        text.set_color("white")

    ax.grid(True, color="#1F1F28", alpha=0.5)
    ax.set_xlabel(f"x [{x_unit}]" if x_unit else "x", color="white")
    ax.set_ylabel(f"y [{y_unit}]" if y_unit else "y", color="white")
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_color("#555566")

    return fig

    
    

    



