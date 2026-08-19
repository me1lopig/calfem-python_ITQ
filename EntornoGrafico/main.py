import streamlit as st
from utils.calfem_utils import solve_portico
from utils.visualization import plot_geometry, plot_loads, plot_deformada, plot_shear_diagram, plot_moment_diagram, plot_axial_diagram
from utils.export_utils import export_to_pdf, export_displacements_to_csv, export_stresses_to_csv, export_reactions_to_csv
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Configuración de la página
st.set_page_config(
    page_title="CALFEM Pórticos",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Aplicar estilos personalizados
st.markdown("""
    <style>
    .stApp {
        background-color: #f0f2f6;
    }
    .stButton>button {
        background-color: #1f77b4;
        color: white;
        border-radius: 5px;
        border: none;
        padding: 10px 20px;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #0d5a8b;
    }
    </style>
""", unsafe_allow_html=True)

# Título y descripción
st.title("🏗️ CALFEM Pórticos")
st.markdown("""
    **Aplicación para el cálculo de pórticos 2D con cargas puntuales, distribuidas, asientos y térmicas.**
    Basado en [CALFEM for Python](https://github.com/CALFEM/calfem-python).
""")

# Inicializar sesión
if "nodes" not in st.session_state:
    st.session_state.nodes = [
        {"id": 1, "x": 0.0, "y": 0.0},
        {"id": 2, "x": 5.0, "y": 0.0},
        {"id": 3, "x": 5.0, "y": 3.0},
        {"id": 4, "x": 0.0, "y": 3.0}
    ]
if "elements" not in st.session_state:
    st.session_state.elements = [
        {"id": 1, "type": "beam", "node1": 1, "node2": 2},
        {"id": 2, "type": "column", "node1": 2, "node2": 3},
        {"id": 3, "type": "beam", "node1": 3, "node2": 4},
        {"id": 4, "type": "column", "node1": 4, "node2": 1}
    ]
if "supports" not in st.session_state:
    st.session_state.supports = [
        {"node": 1, "type": "fixed"},
        {"node": 4, "type": "fixed"}
    ]
if "point_loads" not in st.session_state:
    st.session_state.point_loads = []
if "distributed_loads" not in st.session_state:
    st.session_state.distributed_loads = []
if "settlements" not in st.session_state:
    st.session_state.settlements = []
if "thermal_loads" not in st.session_state:
    st.session_state.thermal_loads = []
if "materials" not in st.session_state:
    st.session_state.materials = [
        {"id": 1, "name": "Acero", "E": 2.1e11, "v": 0.3, "alpha": 1.2e-5, "rho": 7850}
    ]
if "sections" not in st.session_state:
    st.session_state.sections = [
        {"id": 1, "name": "Rectangular 20x30", "type": "rectangular", "b": 0.2, "h": 0.3}
    ]
if "element_properties" not in st.session_state:
    st.session_state.element_properties = [
        {"element": 1, "material": 1, "section": 1},
        {"element": 2, "material": 1, "section": 1},
        {"element": 3, "material": 1, "section": 1},
        {"element": 4, "material": 1, "section": 1}
    ]

# Barra lateral
with st.sidebar:
    st.header("⚙️ Configuración")
    units = st.selectbox("Unidades", ["SI (m, N, Pa)", "Imperial (ft, lb, psi)"])
    scale = st.slider("Escala de deformada", 1, 100, 50)
    st.markdown("---")
    st.markdown("**📚 Documentación**")
    st.markdown("[Guía de uso](#)", unsafe_allow_html=True)

# Pestañas principales
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📐 Geometría", "⚡ Cargas", "🔧 Materiales", "📊 Resultados", "💾 Exportar"
])

# Pestaña de Geometría
with tab1:
    st.header("Definición de Geometría")

    with st.expander("➕ Nodos", expanded=True):
        cols = st.columns([3, 1, 1])
        with cols[0]:
            st.markdown("**Lista de Nodos**")
        with cols[1]:
            if st.button("➕ Añadir Nodo"):
                new_id = max([n["id"] for n in st.session_state.nodes], default=0) + 1
                st.session_state.nodes.append({"id": new_id, "x": 0.0, "y": 0.0})
                st.rerun()
        with cols[2]:
            if st.button("🗑️ Eliminar Último"):
                if st.session_state.nodes:
                    st.session_state.nodes.pop()
                    st.rerun()

        edited_nodes = st.data_editor(
            st.session_state.nodes,
            column_config={
                "id": st.column_config.NumberColumn("ID", disabled=True),
                "x": st.column_config.NumberColumn("X (m)", format="%.2f"),
                "y": st.column_config.NumberColumn("Y (m)", format="%.2f")
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.nodes = edited_nodes

    with st.expander("➕ Elementos (Vigas/Columnas)", expanded=True):
        cols = st.columns([3, 1, 1])
        with cols[0]:
            st.markdown("**Lista de Elementos**")
        with cols[1]:
            if st.button("➕ Añadir Elemento"):
                new_id = max([e["id"] for e in st.session_state.elements], default=0) + 1
                st.session_state.elements.append({
                    "id": new_id,
                    "type": "beam",
                    "node1": 1,
                    "node2": 2
                })
                st.rerun()
        with cols[2]:
            if st.button("🗑️ Eliminar Último"):
                if st.session_state.elements:
                    st.session_state.elements.pop()
                    st.rerun()

        edited_elements = st.data_editor(
            st.session_state.elements,
            column_config={
                "id": st.column_config.NumberColumn("ID", disabled=True),
                "type": st.column_config.SelectColumn(
                    "Tipo",
                    options=["beam", "column"],
                    required=True
                ),
                "node1": st.column_config.NumberColumn("Nodo 1", min_value=1),
                "node2": st.column_config.NumberColumn("Nodo 2", min_value=1)
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.elements = edited_elements

    with st.expander("➕ Apoyos", expanded=True):
        cols = st.columns([3, 1, 1])
        with cols[0]:
            st.markdown("**Lista de Apoyos**")
        with cols[1]:
            if st.button("➕ Añadir Apoyo"):
                st.session_state.supports.append({
                    "node": 1,
                    "type": "fixed"
                })
                st.rerun()
        with cols[2]:
            if st.button("🗑️ Eliminar Último"):
                if st.session_state.supports:
                    st.session_state.supports.pop()
                    st.rerun()

        edited_supports = st.data_editor(
            st.session_state.supports,
            column_config={
                "node": st.column_config.NumberColumn("Nodo", min_value=1),
                "type": st.column_config.SelectColumn(
                    "Tipo",
                    options=["fixed", "pinned", "roller_x", "roller_y"],
                    required=True
                )
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.supports = edited_supports

    st.markdown("### 📊 Vista Previa de la Geometría")
    fig = plot_geometry(
        st.session_state.nodes,
        st.session_state.elements,
        st.session_state.supports
    )
    st.pyplot(fig)

# Pestaña de Cargas
with tab2:
    st.header("Aplicación de Cargas")

    with st.expander("⚡ Cargas Puntuales", expanded=True):
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown("**Lista de Cargas Puntuales**")
        with cols[1]:
            if st.button("➕ Añadir Carga Puntual"):
                st.session_state.point_loads.append({
                    "node": 1,
                    "fx": 0.0,
                    "fy": 0.0,
                    "m": 0.0
                })
                st.rerun()

        edited_point_loads = st.data_editor(
            st.session_state.point_loads,
            column_config={
                "node": st.column_config.NumberColumn("Nodo", min_value=1),
                "fx": st.column_config.NumberColumn("Fx (N)", format="%.2f"),
                "fy": st.column_config.NumberColumn("Fy (N)", format="%.2f"),
                "m": st.column_config.NumberColumn("M (Nm)", format="%.2f")
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.point_loads = edited_point_loads

    with st.expander("⚡ Cargas Distribuidas", expanded=True):
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown("**Lista de Cargas Distribuidas**")
        with cols[1]:
            if st.button("➕ Añadir Carga Distribuida"):
                st.session_state.distributed_loads.append({
                    "element": 1,
                    "qx": 0.0,
                    "qy": 0.0,
                    "type": "uniform"
                })
                st.rerun()

        edited_distributed_loads = st.data_editor(
            st.session_state.distributed_loads,
            column_config={
                "element": st.column_config.NumberColumn("Elemento", min_value=1),
                "qx": st.column_config.NumberColumn("qx (N/m)", format="%.2f"),
                "qy": st.column_config.NumberColumn("qy (N/m)", format="%.2f"),
                "type": st.column_config.SelectColumn(
                    "Tipo",
                    options=["uniform", "triangular"],
                    required=True
                )
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.distributed_loads = edited_distributed_loads

    with st.expander("⚡ Asientos (Desplazamientos Prescritos)", expanded=True):
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown("**Lista de Asientos**")
        with cols[1]:
            if st.button("➕ Añadir Asiento"):
                st.session_state.settlements.append({
                    "node": 1,
                    "dx": 0.0,
                    "dy": 0.0,
                    "theta": 0.0
                })
                st.rerun()

        edited_settlements = st.data_editor(
            st.session_state.settlements,
            column_config={
                "node": st.column_config.NumberColumn("Nodo", min_value=1),
                "dx": st.column_config.NumberColumn("Δx (m)", format="%.4f"),
                "dy": st.column_config.NumberColumn("Δy (m)", format="%.4f"),
                "theta": st.column_config.NumberColumn("θ (rad)", format="%.4f")
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.settlements = edited_settlements

    with st.expander("⚡ Cargas Térmicas", expanded=True):
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown("**Lista de Cargas Térmicas**")
        with cols[1]:
            if st.button("➕ Añadir Carga Térmica"):
                st.session_state.thermal_loads.append({
                    "element": 1,
                    "delta_t": 0.0
                })
                st.rerun()

        edited_thermal_loads = st.data_editor(
            st.session_state.thermal_loads,
            column_config={
                "element": st.column_config.NumberColumn("Elemento", min_value=1),
                "delta_t": st.column_config.NumberColumn("ΔT (°C)", format="%.2f")
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.thermal_loads = edited_thermal_loads

    st.markdown("### 📊 Vista Previa de Cargas")
    fig = plot_loads(
        st.session_state.nodes,
        st.session_state.elements,
        st.session_state.point_loads,
        st.session_state.distributed_loads,
        st.session_state.settlements,
        st.session_state.thermal_loads
    )
    st.pyplot(fig)

# Pestaña de Materiales
with tab3:
    st.header("Definición de Materiales y Secciones")

    with st.expander("➕ Materiales", expanded=True):
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown("**Lista de Materiales**")
        with cols[1]:
            if st.button("➕ Añadir Material"):
                new_id = max([m["id"] for m in st.session_state.materials], default=0) + 1
                st.session_state.materials.append({
                    "id": new_id,
                    "name": f"Material {new_id}",
                    "E": 2.1e11,
                    "v": 0.3,
                    "alpha": 1.2e-5,
                    "rho": 7850
                })
                st.rerun()

        edited_materials = st.data_editor(
            st.session_state.materials,
            column_config={
                "id": st.column_config.NumberColumn("ID", disabled=True),
                "name": st.column_config.TextColumn("Nombre"),
                "E": st.column_config.NumberColumn("E (Pa)", format="%.2e"),
                "v": st.column_config.NumberColumn("ν", format="%.3f"),
                "alpha": st.column_config.NumberColumn("α (1/°C)", format="%.2e"),
                "rho": st.column_config.NumberColumn("ρ (kg/m³)", format="%.1f")
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.materials = edited_materials

    with st.expander("➕ Secciones Transversales", expanded=True):
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown("**Lista de Secciones**")
        with cols[1]:
            if st.button("➕ Añadir Sección"):
                new_id = max([s["id"] for s in st.session_state.sections], default=0) + 1
                st.session_state.sections.append({
                    "id": new_id,
                    "name": f"Sección {new_id}",
                    "type": "rectangular",
                    "b": 0.2,
                    "h": 0.3
                })
                st.rerun()

        edited_sections = st.data_editor(
            st.session_state.sections,
            column_config={
                "id": st.column_config.NumberColumn("ID", disabled=True),
                "name": st.column_config.TextColumn("Nombre"),
                "type": st.column_config.SelectColumn(
                    "Tipo",
                    options=["rectangular", "circular", "I", "T", "custom"],
                    required=True
                ),
                "b": st.column_config.NumberColumn("b (m)", format="%.3f"),
                "h": st.column_config.NumberColumn("h (m)", format="%.3f"),
                "d": st.column_config.NumberColumn("D (m)", format="%.3f"),
                "bf": st.column_config.NumberColumn("bf (m)", format="%.3f"),
                "tf": st.column_config.NumberColumn("tf (m)", format="%.3f"),
                "tw": st.column_config.NumberColumn("tw (m)", format="%.3f")
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.sections = edited_sections

    with st.expander("➕ Asignar Propiedades a Elementos", expanded=True):
        st.markdown("**Asignación de Materiales y Secciones a Elementos**")

        edited_element_properties = st.data_editor(
            st.session_state.element_properties,
            column_config={
                "element": st.column_config.NumberColumn("Elemento", min_value=1),
                "material": st.column_config.NumberColumn("Material", min_value=1),
                "section": st.column_config.NumberColumn("Sección", min_value=1)
            },
            hide_index=True,
            num_rows="dynamic"
        )
        st.session_state.element_properties = edited_element_properties

# Pestaña de Resultados
with tab4:
    st.header("Resultados del Análisis")

    if st.button("🔍 Resolver Sistema", type="primary"):
        with st.spinner("Calculando..."):
            try:
                results = solve_portico(
                    st.session_state.nodes,
                    st.session_state.elements,
                    st.session_state.supports,
                    st.session_state.point_loads,
                    st.session_state.distributed_loads,
                    st.session_state.settlements,
                    st.session_state.thermal_loads,
                    st.session_state.materials,
                    st.session_state.sections,
                    st.session_state.element_properties
                )
                st.session_state.results = results
                st.session_state.solved = True
                st.success("✅ Análisis completado con éxito!")
            except Exception as e:
                st.error(f"❌ Error al resolver el sistema: {e}")

    if "solved" in st.session_state and st.session_state.solved:
        results = st.session_state.results

        with st.expander("📈 Deformada", expanded=True):
            fig = plot_deformada(
                st.session_state.nodes,
                st.session_state.elements,
                results["displacements"],
                scale
            )
            st.pyplot(fig)

        with st.expander("📊 Diagramas de Esfuerzos", expanded=True):
            cols = st.columns(3)
            with cols[0]:
                st.markdown("**Cortantes (V)**")
                fig_shear = plot_shear_diagram(
                    st.session_state.nodes,
                    st.session_state.elements,
                    results["shear_forces"]
                )
                st.pyplot(fig_shear)
            with cols[1]:
                st.markdown("**Momentos (M)**")
                fig_moment = plot_moment_diagram(
                    st.session_state.nodes,
                    st.session_state.elements,
                    results["bending_moments"]
                )
                st.pyplot(fig_moment)
            with cols[2]:
                st.markdown("**Axiales (N)**")
                fig_axial = plot_axial_diagram(
                    st.session_state.nodes,
                    st.session_state.elements,
                    results["axial_forces"]
                )
                st.pyplot(fig_axial)

        with st.expander("🔧 Reacciones en Apoyos", expanded=True):
            st.dataframe(
                results["reactions"],
                column_config={
                    "node": st.column_config.NumberColumn("Nodo"),
                    "fx": st.column_config.NumberColumn("Fx (N)", format="%.2f"),
                    "fy": st.column_config.NumberColumn("Fy (N)", format="%.2f"),
                    "m": st.column_config.NumberColumn("M (Nm)", format="%.2f")
                },
                hide_index=True
            )

        with st.expander("📋 Desplazamientos Nodales", expanded=True):
            st.dataframe(
                results["displacements"],
                column_config={
                    "node": st.column_config.NumberColumn("Nodo"),
                    "dx": st.column_config.NumberColumn("Δx (m)", format="%.4f"),
                    "dy": st.column_config.NumberColumn("Δy (m)", format="%.4f"),
                    "theta": st.column_config.NumberColumn("θ (rad)", format="%.4f")
                },
                hide_index=True
            )

        with st.expander("📋 Esfuerzos en Elementos", expanded=True):
            st.dataframe(
                results["element_stresses"],
                column_config={
                    "element": st.column_config.NumberColumn("Elemento"),
                    "N": st.column_config.NumberColumn("Axial (N)", format="%.2f"),
                    "V": st.column_config.NumberColumn("Cortante (N)", format="%.2f"),
                    "M": st.column_config.NumberColumn("Momento (Nm)", format="%.2f")
                },
                hide_index=True
            )

# Pestaña de Exportar
with tab5:
    st.header("Exportar Resultados")

    if "solved" not in st.session_state or not st.session_state.solved:
        st.warning("⚠️ Primero debes resolver el sistema para exportar resultados.")
    else:
        results = st.session_state.results

        with st.expander("📄 Exportar a PDF", expanded=True):
            if st.button("📥 Generar Informe PDF"):
                pdf_path = export_to_pdf(
                    st.session_state.nodes,
                    st.session_state.elements,
                    st.session_state.point_loads,
                    st.session_state.distributed_loads,
                    st.session_state.settlements,
                    st.session_state.thermal_loads,
                    results
                )
                with open(pdf_path, "rb") as f:
                    st.download_button(
                        label="📥 Descargar Informe PDF",
                        data=f,
                        file_name="informe_portico.pdf",
                        mime="application/pdf"
                    )

        with st.expander("📊 Exportar a CSV", expanded=True):
            cols = st.columns(3)
            with cols[0]:
                if st.button("📥 Desplazamientos CSV"):
                    csv_data = export_displacements_to_csv(results["displacements"])
                    st.download_button(
                        label="📥 Descargar CSV",
                        data=csv_data,
                        file_name="desplazamientos.csv",
                        mime="text/csv"
                    )
            with cols[1]:
                if st.button("📥 Esfuerzos CSV"):
                    csv_data = export_stresses_to_csv(results["element_stresses"])
                    st.download_button(
                        label="📥 Descargar CSV",
                        data=csv_data,
                        file_name="esfuerzos.csv",
                        mime="text/csv"
                    )
            with cols[2]:
                if st.button("📥 Reacciones CSV"):
                    csv_data = export_reactions_to_csv(results["reactions"])
                    st.download_button(
                        label="📥 Descargar CSV",
                        data=csv_data,
                        file_name="reacciones.csv",
                        mime="text/csv"
                    )

        with st.expander("🖼️ Exportar Imágenes", expanded=True):
            cols = st.columns(2)
            with cols[0]:
                if st.button("📥 Deformada PNG"):
                    fig = plot_deformada(
                        st.session_state.nodes,
                        st.session_state.elements,
                        results["displacements"],
                        scale
                    )
                    img_path = "deformada.png"
                    fig.savefig(img_path, dpi=300, bbox_inches="tight")
                    with open(img_path, "rb") as f:
                        st.download_button(
                            label="📥 Descargar PNG",
                            data=f,
                            file_name="deformada.png",
                            mime="image/png"
                        )
            with cols[1]:
                if st.button("📥 Diagramas PNG"):
                    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 12))
                    plot_shear_diagram(st.session_state.nodes, st.session_state.elements, results["shear_forces"], ax=ax1)
                    plot_moment_diagram(st.session_state.nodes, st.session_state.elements, results["bending_moments"], ax=ax2)
                    plot_axial_diagram(st.session_state.nodes, st.session_state.elements, results["axial_forces"], ax=ax3)
                    plt.tight_layout()
                    img_path = "diagramas.png"
                    fig.savefig(img_path, dpi=300, bbox_inches="tight")
                    with open(img_path, "rb") as f:
                        st.download_button(
                            label="📥 Descargar PNG",
                            data=f,
                            file_name="diagramas.png",
                            mime="image/png"
                        )
                    plt.close(fig)
