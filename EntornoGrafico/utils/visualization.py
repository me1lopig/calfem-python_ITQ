import matplotlib.pyplot as plt
import numpy as np


def plot_geometry(nodes, elements, supports):
    """
    Dibuja la geometría del pórtico.
    """
    fig, ax = plt.subplots(figsize=(10, 6))

    # Dibujar nodos
    node_coords = np.array([[n["x"], n["y"]] for n in nodes])
    ax.scatter(node_coords[:, 0], node_coords[:, 1], c="red", s=100, zorder=5)
    for i, (x, y) in enumerate(node_coords):
        ax.text(x, y, f"{i+1}", ha="center", va="center", color="white")

    # Dibujar elementos
    for elem in elements:
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [node_coords[n1, 1], node_coords[n2, 1]]
        color = "blue" if elem["type"] == "beam" else "green"
        ax.plot(x, y, color=color, linewidth=2)

    # Dibujar apoyos
    support_symbols = {
        "fixed": "▉",      # Apoyo fijo
        "pinned": "△",     # Articulado
        "roller_x": "◀",   # Móvil en x
        "roller_y": "▲"    # Móvil en y
    }
    for support in supports:
        node_idx = support["node"] - 1
        x, y = node_coords[node_idx]
        symbol = support_symbols.get(support["type"], "?")
        ax.text(x, y - 0.5, symbol, ha="center", va="center", fontsize=20)

    ax.set_aspect("equal")
    ax.grid(True)
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_title("Geometría del Pórtico")
    plt.close()
    return fig


def plot_loads(nodes, elements, point_loads, distributed_loads, settlements, thermal_loads):
    """
    Dibuja la geometría con las cargas aplicadas.
    """
    fig, ax = plt.subplots(figsize=(10, 6))

    # Dibujar geometría base
    node_coords = np.array([[n["x"], n["y"]] for n in nodes])
    ax.scatter(node_coords[:, 0], node_coords[:, 1], c="red", s=100, zorder=5)
    for elem in elements:
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [node_coords[n1, 1], node_coords[n2, 1]]
        color = "blue" if elem["type"] == "beam" else "green"
        ax.plot(x, y, color=color, linewidth=2)

    # Dibujar cargas puntuales
    for load in point_loads:
        node_idx = load["node"] - 1
        x, y = node_coords[node_idx]
        if load["fx"] != 0:
            ax.arrow(x, y, 0.5 * load["fx"] / abs(load["fx"]) if load["fx"] != 0 else 0.5,
                     0, head_width=0.2, head_length=0.3, fc="red", ec="red")
        if load["fy"] != 0:
            ax.arrow(x, y, 0, 0.5 * load["fy"] / abs(load["fy"]) if load["fy"] != 0 else 0.5,
                     head_width=0.2, head_length=0.3, fc="red", ec="red")
        if load["m"] != 0:
            ax.text(x, y + 0.5, f"M={load['m']:.1f} Nm", ha="center", color="red")

    # Dibujar cargas distribuidas
    for load in distributed_loads:
        elem = next(e for e in elements if e["id"] == load["element"])
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [node_coords[n1, 1], node_coords[n2, 1]]
        if load["qy"] != 0:
            # Dibujar flechas a lo largo del elemento
            num_arrows = 3
            for i in range(num_arrows):
                xi = x[0] + (x[1] - x[0]) * (i + 1) / (num_arrows + 1)
                yi = y[0] + (y[1] - y[0]) * (i + 1) / (num_arrows + 1)
                ax.arrow(xi, yi, 0, -0.3 * load["qy"] / abs(load["qy"]) if load["qy"] != 0 else -0.3,
                         head_width=0.1, head_length=0.2, fc="orange", ec="orange")

    # Dibujar asientos
    for settlement in settlements:
        node_idx = settlement["node"] - 1
        x, y = node_coords[node_idx]
        if settlement["dx"] != 0:
            ax.arrow(x, y, settlement["dx"], 0, head_width=0.1, head_length=0.2, fc="purple", ec="purple")
        if settlement["dy"] != 0:
            ax.arrow(x, y, 0, settlement["dy"], head_width=0.1, head_length=0.2, fc="purple", ec="purple")

    ax.set_aspect("equal")
    ax.grid(True)
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_title("Cargas Aplicadas al Pórtico")
    plt.close()
    return fig


def plot_deformada(nodes, elements, displacements, scale=50):
    """
    Dibuja la geometría original y la deformada exagerada.
    """
    fig, ax = plt.subplots(figsize=(10, 6))

    # Coordenadas originales
    node_coords = np.array([[n["x"], n["y"]] for n in nodes])

    # Coordenadas deformadas (escaladas)
    displaced_coords = node_coords.copy()
    for disp in displacements:
        node_idx = disp["node"] - 1
        displaced_coords[node_idx, 0] += disp["dx"] * scale
        displaced_coords[node_idx, 1] += disp["dy"] * scale

    # Dibujar geometría original
    for elem in elements:
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [node_coords[n1, 1], node_coords[n2, 1]]
        color = "blue" if elem["type"] == "beam" else "green"
        ax.plot(x, y, color=color, linewidth=2, linestyle="--", alpha=0.5, label="Original")

    # Dibujar geometría deformada
    for elem in elements:
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [displaced_coords[n1, 0], displaced_coords[n2, 0]]
        y = [displaced_coords[n1, 1], displaced_coords[n2, 1]]
        color = "red" if elem["type"] == "beam" else "orange"
        ax.plot(x, y, color=color, linewidth=2, label="Deformada")

    # Dibujar nodos originales y deformados
    ax.scatter(node_coords[:, 0], node_coords[:, 1], c="blue", s=100, zorder=5, label="Nodos originales")
    ax.scatter(displaced_coords[:, 0], displaced_coords[:, 1], c="red", s=100, zorder=5, label="Nodos deformados")

    # Dibujar apoyos
    support_symbols = {
        "fixed": "▉",
        "pinned": "△",
        "roller_x": "◀",
        "roller_y": "▲"
    }
    for support in st.session_state.supports:
        node_idx = support["node"] - 1
        x, y = node_coords[node_idx]
        symbol = support_symbols.get(support["type"], "?")
        ax.text(x, y - 0.5, symbol, ha="center", va="center", fontsize=20)

    ax.set_aspect("equal")
    ax.grid(True)
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_title(f"Deformada (Escala x{scale})")
    ax.legend()
    plt.close()
    return fig


def plot_shear_diagram(nodes, elements, shear_forces, ax=None):
    """
    Dibuja el diagrama de fuerzas cortantes.
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 4))
    else:
        fig = ax.get_figure()

    node_coords = np.array([[n["x"], n["y"]] for n in nodes])

    # Dibujar geometría
    for elem in elements:
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [node_coords[n1, 1], node_coords[n2, 1]]
        ax.plot(x, y, color="gray", linewidth=1, linestyle="--")

    # Dibujar diagrama de cortantes
    for i, elem in enumerate(elements):
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [shear_forces[i], shear_forces[i]]  # Valor constante en el elemento
        ax.plot(x, y, color="red", linewidth=2)

    ax.set_xlabel("X (m)")
    ax.set_ylabel("Fuerza Cortante (N)")
    ax.set_title("Diagrama de Fuerzas Cortantes")
    ax.grid(True)
    plt.close(fig)
    return fig


def plot_moment_diagram(nodes, elements, bending_moments, ax=None):
    """
    Dibuja el diagrama de momentos flectores.
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 4))
    else:
        fig = ax.get_figure()

    node_coords = np.array([[n["x"], n["y"]] for n in nodes])

    # Dibujar geometría
    for elem in elements:
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [node_coords[n1, 1], node_coords[n2, 1]]
        ax.plot(x, y, color="gray", linewidth=1, linestyle="--")

    # Dibujar diagrama de momentos
    for i, elem in enumerate(elements):
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [bending_moments[i], bending_moments[i]]  # Valor constante en el elemento
        ax.plot(x, y, color="blue", linewidth=2)

    ax.set_xlabel("X (m)")
    ax.set_ylabel("Momento Flector (Nm)")
    ax.set_title("Diagrama de Momentos Flectores")
    ax.grid(True)
    plt.close(fig)
    return fig


def plot_axial_diagram(nodes, elements, axial_forces, ax=None):
    """
    Dibuja el diagrama de fuerzas axiales.
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 4))
    else:
        fig = ax.get_figure()

    node_coords = np.array([[n["x"], n["y"]] for n in nodes])

    # Dibujar geometría
    for elem in elements:
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [node_coords[n1, 1], node_coords[n2, 1]]
        ax.plot(x, y, color="gray", linewidth=1, linestyle="--")

    # Dibujar diagrama de axiales
    for i, elem in enumerate(elements):
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        x = [node_coords[n1, 0], node_coords[n2, 0]]
        y = [axial_forces[i], axial_forces[i]]  # Valor constante en el elemento
        ax.plot(x, y, color="green", linewidth=2)

    ax.set_xlabel("X (m)")
    ax.set_ylabel("Fuerza Axial (N)")
    ax.set_title("Diagrama de Fuerzas Axiales")
    ax.grid(True)
    plt.close(fig)
    return fig
