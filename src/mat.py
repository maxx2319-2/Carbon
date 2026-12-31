import math
from matplotlib.figure import Figure
import numpy as np
from quantity import quantity



def unit_of(q):
    return quantity(1,q.dimension,q.current_units)

def factor(a, b):
    return quantity.si_convert(a).value / quantity.si_convert(b).value

class Vector:
    def __init__(self,cordinates, unit = None):
        unit = quantity.simplify_units(unit or quantity(1, {}, {}))
        self.cordinates = [float(c) * unit.value + 0.0 for c in cordinates]
        self.unit = unit_of(unit)

    @staticmethod
    def from_quantities(values):
        if any(isinstance(v, Vector) for v in values):
            raise ValueError("en vektor kan ikke indeholde en vektor")
        unit = unit_of(values[0])
        if any(v.dimension != unit.dimension for v in values):
            raise ValueError("alle koordinater i en vektor skal have samme enhed")
        return Vector([factor(v, unit) for v in values], unit)


    def __str__(self):
          v = "{" + ", ".join(str(c) for c in self.cordinates) + "}"
          unit = str(self.unit).partition(" ")[2]
          return f"{v}[{unit}]" if unit else v

    def converted(self, other):
        if len(self) != len(other):
            raise ValueError("vektorerne skal have samme længde")
        if self.unit.dimension != other.unit.dimension:
            raise ValueError("vektorerne skal have samme enhed")
        f = factor(other.unit, self.unit)
        return [c * f for c in other.cordinates]

    def __add__(self, other):
        return Vector([x + y for x, y in zip(self.cordinates, self.converted(other))], self.unit)

    def __sub__(self, other):
        return Vector([x - y for x, y in zip(self.cordinates, self.converted(other))], self.unit)

    def __abs__(self):
        return quantity(math.sqrt(sum(x**2 for x in self.cordinates)), self.unit.dimension, self.unit.current_units)

    def __pow__(self, power):
        raise ValueError("en vektor kan ikke opløftes i en potens")


    def __len__(self):
         return len(self.cordinates)

    def __getitem__(self, key):
        return self.cordinates[key]

    def __setitem__(self, key, value):
        try: value = float(value)
        except: raise ValueError("alle index i en vektor skal være tal")
        self.cordinates[key] = value

    @staticmethod
    def dot_product(a,b):
        if len(a) != len(b):
            raise ValueError("vektorerne skal have samme længde")
        unit = a.unit * b.unit
        return quantity.simplify_units(quantity(sum(x * y for x, y in zip(a.cordinates, b.cordinates)), unit.dimension, unit.current_units))

    @staticmethod
    def cross_product(a, b):
        if len(a) != 3 or len(b) != 3:
            raise ValueError("du kan kun lave kryds product med 3d vektorer")
        a, b, unit = a.cordinates, b.cordinates, a.unit * b.unit
        return Vector([a[1]*b[2] - a[2]*b[1],
            a[2]*b[0] - a[0]*b[2],
            a[0]*b[1] - a[1]*b[0]], unit)

    @staticmethod
    def scalar_product(k,a):
        return Vector([k.value * x for x in a.cordinates], unit_of(k) * a.unit)

    @staticmethod
    def det(*args):
        for part in args:
            if len(part) != len(args):
                raise ValueError("Der skal være lige så mange vektorer som længden af vektorerne")
        unit = quantity(1, {}, {})
        for part in args:
            unit = unit * part.unit
        return quantity(float(np.linalg.det(np.array([part.cordinates for part in args]))), unit.dimension, unit.current_units)

    @staticmethod
    def enhedsvektor(a):
        length = abs(a).value
        if length == 0:
            raise ValueError("nulvektoren har ingen enhedsvektor")
        return Vector([x / length for x in a.cordinates])

    @staticmethod
    def vinkel_mellem_vektorer(a,b):
        if len(a) != len(b):
            raise ValueError("vektorerne skal have samme længde")
        top = sum(x * y for x, y in zip(a.cordinates, b.cordinates))
        bottom = abs(a).value*abs(b).value
        if bottom == 0:
            raise ValueError("du kan ikke finde vinklen med en nulvektor")
        return math.acos(max(-1, min(1, top/bottom)))

    @staticmethod
    def tværvektor(a):
        if len(a) != 2:
            raise ValueError("du kan kun finde en tvær vektor for 2d vektorer")
        return Vector([-a[1], a[0]], a.unit)


    @staticmethod

    def projektion(a,b):
        if len(a) != len(b):
            raise ValueError("vektorerne skal have samme længde")
        bottom = abs(b).value**2
        if bottom == 0:
            raise ValueError("du kan ikke projicere på en nulvektor")
        top = sum(x * y for x, y in zip(a.cordinates, b.cordinates))
        return Vector([top / bottom * y for y in b.cordinates], a.unit)



    @staticmethod
    def plot(*vectors):
        dims = {len(v) for v in vectors}
        if dims != {2} and dims != {3}:
            raise ValueError("du kan kun plotte 2D eller 3D vektorer, og de skal have samme dimension")
        unit = vectors[0].unit
        if any(v.unit.dimension != unit.dimension for v in vectors):
            raise ValueError("vektorerne har ikke samme enhed")
        three_d = dims == {3}
        colors = ["#00d9ff", "#ff6ec7", "#ffd166", "#06ffa5", "#c77dff", "#ff9e6d"]
        coords = [[x * factor(v.unit, unit) for x in v.cordinates] for v in vectors]
        lim = max(abs(x) for c in coords for x in c)*1.2 or 1
        fig = Figure(figsize=(5, 4),layout="constrained")
        fig.patch.set_facecolor("#404040")
        if three_d:
            ax = fig.add_subplot(projection="3d")
            ax.set_facecolor("#404040")
            ax.set_zlim(-lim, lim)
            for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
                axis.set_pane_color("#323232")
            style = {"arrow_length_ratio": 0.1, "linewidth": 2}
        else:
            ax = fig.add_subplot()
            ax.set_facecolor("#323232")
            ax.axhline(0, color="#858585", linewidth=1)
            ax.axvline(0, color="#858585", linewidth=1)
            ax.grid(True, color="#1F1F28", alpha=0.5)
            ax.set_aspect("equal")
            style = {"angles": "xy", "scale_units": "xy", "scale": 1}
            
        for i, c in enumerate(coords):
            ax.quiver(*[0] * len(c), *c, color=colors[i % len(colors)], label=str(Vector(c)), **style)

        name = str(unit).partition(" ")[2]
        ending = f" [{name}]" if name else ""
        ax.set_xlabel("x" + ending, color="white")
        ax.set_ylabel("y" + ending, color="white")
        if three_d:
            ax.set_zlabel("z" + ending, color="white")
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.tick_params(colors="white")
        legend = ax.legend(loc="upper left", frameon=False, fontsize="small")
        for text in legend.get_texts():
            text.set_color("white")
        return fig