from fpdf import FPDF
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import tempfile
import os


def export_to_pdf(
    nodes, elements,
    point_loads, distributed_loads, settlements, thermal_loads,
    results
):
    """
    Genera un informe PDF con los resultados del análisis.
    """
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Informe de Análisis de Pórtico", ln=True, align="C")
    pdf.set_font("Arial", "", 12)

    # Sección: Geometría
    pdf.cell(0, 10, "1. Geometría", ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 10, f"Número de nodos: {len(nodes)}", ln=True)
    pdf.cell(0, 10, f"Número de elementos: {len(elements)}", ln=True)

    # Guardar imagen de geometría temporalmente
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        from utils.visualization import plot_geometry
        fig = plot_geometry(nodes, elements, [s for s in st.session_state.supports])
        fig.savefig(tmp.name, dpi=300, bbox_inches="tight")
        pdf.image(tmp.name, x=10, w=180)
        os.unlink(tmp.name)

    # Sección: Cargas
    pdf.cell(0, 10, "2. Cargas Aplicadas", ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 10, f"Cargas puntuales: {len(point_loads)}", ln=True)
    pdf.cell(0, 10, f"Cargas distribuidas: {len(distributed_loads)}", ln=True)
    pdf.cell(0, 10, f"Asientos: {len(settlements)}", ln=True)
    pdf.cell(0, 10, f"Cargas térmicas: {len(thermal_loads)}", ln=True)

    # Guardar imagen de cargas temporalmente
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        from utils.visualization import plot_loads
        fig = plot_loads(
            nodes, elements,
            point_loads, distributed_loads, settlements, thermal_loads
        )
        fig.savefig(tmp.name, dpi=300, bbox_inches="tight")
        pdf.image(tmp.name, x=10, w=180)
        os.unlink(tmp.name)

    # Sección: Resultados
    pdf.cell(0, 10, "3. Resultados", ln=True)

    # Deformada
    pdf.cell(0, 10, "Deformada:", ln=True)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        from utils.visualization import plot_deformada
        fig = plot_deformada(nodes, elements, results["displacements"], 50)
        fig.savefig(tmp.name, dpi=300, bbox_inches="tight")
        pdf.image(tmp.name, x=10, w=180)
        os.unlink(tmp.name)

    # Diagramas de esfuerzos
    pdf.cell(0, 10, "Diagramas de Esfuerzos:", ln=True)
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 12))
    from utils.visualization import plot_shear_diagram, plot_moment_diagram, plot_axial_diagram
    plot_shear_diagram(nodes, elements, results["shear_forces"], ax=ax1)
    plot_moment_diagram(nodes, elements, results["bending_moments"], ax=ax2)
    plot_axial_diagram(nodes, elements, results["axial_forces"], ax=ax3)
    plt.tight_layout()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        fig.savefig(tmp.name, dpi=300, bbox_inches="tight")
        pdf.image(tmp.name, x=10, w=180)
        os.unlink(tmp.name)
        plt.close(fig)

    # Reacciones
    pdf.cell(0, 10, "Reacciones en Apoyos:", ln=True)
    pdf.set_font("Arial", "", 8)
    col_widths = [30, 40, 40, 40]
    for row in [["Nodo", "Fx (N)", "Fy (N)", "M (Nm)"]]:
        for item in row:
            pdf.cell(col_widths[row.index(item)], 10, str(item), border=1)
        pdf.ln()
    for reaction in results["reactions"]:
        row = [
            str(reaction["node"]),
            f"{reaction['fx']:.2f}",
            f"{reaction['fy']:.2f}",
            f"{reaction['m']:.2f}"
        ]
        for item in row:
            pdf.cell(col_widths[row.index(item)], 10, str(item), border=1)
        pdf.ln()

    # Guardar PDF temporalmente
    pdf_path = tempfile.mktemp(suffix=".pdf")
    pdf.output(pdf_path)
    return pdf_path


def export_displacements_to_csv(displacements):
    """
    Exporta desplazamientos nodales a CSV.
    """
    df = pd.DataFrame(displacements)
    return df.to_csv(index=False).encode("utf-8")


def export_stresses_to_csv(element_stresses):
    """
    Exporta esfuerzos en elementos a CSV.
    """
    df = pd.DataFrame(element_stresses)
    return df.to_csv(index=False).encode("utf-8")


def export_reactions_to_csv(reactions):
    """
    Exporta reacciones en apoyos a CSV.
    """
    df = pd.DataFrame(reactions)
    return df.to_csv(index=False).encode("utf-8")
