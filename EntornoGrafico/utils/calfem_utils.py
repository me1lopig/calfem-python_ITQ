import numpy as np
import calfem.core as cfc
import calfem.utils as cfu


def solve_portico(
    nodes, elements, supports,
    point_loads, distributed_loads, settlements, thermal_loads,
    materials, sections, element_properties
):
    """
    Resuelve un pórtico 2D usando CALFEM.

    Parámetros:
    -----------
    nodes : list
        Lista de nodos con claves "id", "x", "y".
    elements : list
        Lista de elementos con claves "id", "type", "node1", "node2".
    supports : list
        Lista de apoyos con claves "node", "type".
    point_loads : list
        Lista de cargas puntuales con claves "node", "fx", "fy", "m".
    distributed_loads : list
        Lista de cargas distribuidas con claves "element", "qx", "qy", "type".
    settlements : list
        Lista de asientos con claves "node", "dx", "dy", "theta".
    thermal_loads : list
        Lista de cargas térmicas con claves "element", "delta_t".
    materials : list
        Lista de materiales con claves "id", "E", "v", "alpha", "rho".
    sections : list
        Lista de secciones con claves "id", "type", y dimensiones.
    element_properties : list
        Lista de propiedades de elementos con claves "element", "material", "section".

    Retorna:
    --------
    dict
        Diccionario con resultados:
        - "displacements": Desplazamientos nodales.
        - "shear_forces": Fuerzas cortantes en elementos.
        - "bending_moments": Momentos flectores en elementos.
        - "axial_forces": Fuerzas axiales en elementos.
        - "reactions": Reacciones en apoyos.
        - "element_stresses": Esfuerzos en elementos.
    """
    # 1. Convertir nodos a coordenadas y topología
    n_nodes = len(nodes)
    n_elements = len(elements)

    # Coordenadas de nodos (x, y)
    coords = np.zeros((n_nodes, 2))
    for i, node in enumerate(nodes):
        coords[i, 0] = node["x"]
        coords[i, 1] = node["y"]

    # Topología de elementos (edof)
    # Cada elemento de viga/columna en 2D tiene 3 DOFs por nodo: [u, v, θ]
    edof = np.zeros((n_elements, 6), dtype=int)
    for i, elem in enumerate(elements):
        n1 = elem["node1"] - 1  # 0-indexed
        n2 = elem["node2"] - 1
        edof[i, :] = [3*n1+1, 3*n1+2, 3*n1+3, 3*n2+1, 3*n2+2, 3*n2+3]

    # 2. Definir propiedades de materiales y secciones
    # Crear diccionarios para acceso rápido
    material_dict = {m["id"]: m for m in materials}
    section_dict = {s["id"]: s for s in sections}

    # Propiedades de elementos (E, A, I)
    ep_list = []
    for elem_prop in element_properties:
        elem_id = elem_prop["element"]
        mat_id = elem_prop["material"]
        sec_id = elem_prop["section"]

        mat = material_dict[mat_id]
        sec = section_dict[sec_id]

        # Calcular propiedades de la sección
        if sec["type"] == "rectangular":
            b, h = sec["b"], sec["h"]
            A = b * h
            I = (b * h**3) / 12
        elif sec["type"] == "circular":
            d = sec["d"]
            A = np.pi * (d/2)**2
            I = np.pi * (d/4)**4
        elif sec["type"] == "I":
            bf, tf, tw, h = sec["bf"], sec["tf"], sec["tw"], sec["h"]
            A = bf * tf + tw * (h - tf)
            I = (bf * h**3 - (bf - tw) * (h - 2*tf)**3) / 12
        else:
            A = 1.0  # Valor por defecto
            I = 1.0

        E = mat["E"]
        v = mat["v"]
        alpha = mat["alpha"]
        ep_list.append([E, A, I, v, alpha])

    # 3. Ensamblar matriz de rigidez global
    n_dofs = 3 * n_nodes
    K = np.zeros((n_dofs, n_dofs))

    for i, elem in enumerate(elements):
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        ex = np.array([coords[n1, 0], coords[n2, 0]])
        ey = np.array([coords[n1, 1], coords[n2, 1]])
        ep = ep_list[i]

        # Matriz de rigidez local (viga 2D)
        Ke = cfc.beam2e(ex, ey, ep[:3])  # [E, A, I]
        cfc.assem(edof[i, :], K, Ke)

    # 4. Aplicar cargas
    f = np.zeros((n_dofs, 1))

    # Cargas puntuales
    for load in point_loads:
        node_idx = load["node"] - 1
        dof_x = 3 * node_idx + 1
        dof_y = 3 * node_idx + 2
        dof_theta = 3 * node_idx + 3
        f[dof_x - 1] += load["fx"]
        f[dof_y - 1] += load["fy"]
        f[dof_theta - 1] += load["m"]

    # Cargas distribuidas (convertir a cargas nodales equivalentes)
    for load in distributed_loads:
        elem_id = load["element"] - 1
        elem = elements[elem_id]
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        L = np.sqrt((coords[n2, 0] - coords[n1, 0])**2 + (coords[n2, 1] - coords[n1, 1])**2)

        # Carga equivalente en nodos (simplificación: carga uniforme)
        if load["type"] == "uniform":
            fx_eq = load["qx"] * L / 2
            fy_eq = load["qy"] * L / 2
            # Aplicar en ambos nodos
            dof_x1 = 3 * n1 + 1
            dof_y1 = 3 * n1 + 2
            dof_x2 = 3 * n2 + 1
            dof_y2 = 3 * n2 + 2
            f[dof_x1 - 1] += fx_eq
            f[dof_y1 - 1] += fy_eq
            f[dof_x2 - 1] += fx_eq
            f[dof_y2 - 1] += fy_eq

    # Cargas térmicas (deformación por temperatura)
    for load in thermal_loads:
        elem_id = load["element"] - 1
        elem = elements[elem_id]
        mat_id = next(
            ep["material"] for ep in element_properties if ep["element"] == elem_id + 1
        )
        alpha = material_dict[mat_id]["alpha"]
        delta_t = load["delta_t"]
        E = material_dict[mat_id]["E"]
        sec_id = next(
            ep["section"] for ep in element_properties if ep["element"] == elem_id + 1
        )
        sec = section_dict[sec_id]
        if sec["type"] == "rectangular":
            b, h = sec["b"], sec["h"]
            A = b * h
        else:
            A = 1.0

        # Fuerza equivalente por temperatura: N = E * A * alpha * delta_t
        N_thermal = E * A * alpha * delta_t
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        dof_x1 = 3 * n1 + 1
        dof_x2 = 3 * n2 + 1
        f[dof_x1 - 1] += -N_thermal / 2  # Fuerza en nodo 1
        f[dof_x2 - 1] += N_thermal / 2   # Fuerza en nodo 2

    # 5. Aplicar condiciones de borde (apoyos)
    bc = []
    bc_val = []

    for support in supports:
        node_idx = support["node"] - 1
        if support["type"] == "fixed":
            # Fijar todos los DOFs del nodo
            bc.extend([3*node_idx + 1, 3*node_idx + 2, 3*node_idx + 3])
            bc_val.extend([0.0, 0.0, 0.0])
        elif support["type"] == "pinned":
            # Fijar desplazamientos (permitir rotación)
            bc.extend([3*node_idx + 1, 3*node_idx + 2])
            bc_val.extend([0.0, 0.0])
        elif support["type"] == "roller_x":
            # Fijar desplazamiento en y
            bc.append(3*node_idx + 2)
            bc_val.append(0.0)
        elif support["type"] == "roller_y":
            # Fijar desplazamiento en x
            bc.append(3*node_idx + 1)
            bc_val.append(0.0)

    # Asientos (desplazamientos prescritos)
    for settlement in settlements:
        node_idx = settlement["node"] - 1
        if settlement["dx"] != 0:
            bc.append(3*node_idx + 1)
            bc_val.append(settlement["dx"])
        if settlement["dy"] != 0:
            bc.append(3*node_idx + 2)
            bc_val.append(settlement["dy"])
        if settlement["theta"] != 0:
            bc.append(3*node_idx + 3)
            bc_val.append(settlement["theta"])

    # 6. Resolver el sistema
    a, r = cfc.solveq(K, f, bc, bc_val)

    # 7. Postprocesado: Extraer desplazamientos, esfuerzos, reacciones
    # Desplazamientos nodales
    displacements = []
    for i in range(n_nodes):
        displacements.append({
            "node": i + 1,
            "dx": a[3*i],
            "dy": a[3*i + 1],
            "theta": a[3*i + 2]
        })

    # Reacciones en apoyos
    reactions = []
    for support in supports:
        node_idx = support["node"] - 1
        dof_x = 3 * node_idx + 1
        dof_y = 3 * node_idx + 2
        dof_theta = 3 * node_idx + 3
        reactions.append({
            "node": node_idx + 1,
            "fx": r[dof_x - 1] if dof_x in bc else 0.0,
            "fy": r[dof_y - 1] if dof_y in bc else 0.0,
            "m": r[dof_theta - 1] if dof_theta in bc else 0.0
        })

    # Esfuerzos en elementos (fuerza axial, cortante, momento)
    shear_forces = []
    bending_moments = []
    axial_forces = []
    element_stresses = []

    for i, elem in enumerate(elements):
        n1 = elem["node1"] - 1
        n2 = elem["node2"] - 1
        ex = np.array([coords[n1, 0], coords[n2, 0]])
        ey = np.array([coords[n1, 1], coords[n2, 1]])
        ep = ep_list[i]

        # Extraer desplazamientos del elemento
        ed = cfc.extract_ed(edof[i, :], a)

        # Calcular esfuerzos
        es, et = cfc.beam2s(ex, ey, ep[:3], ed)
        axial_forces.append(et[0])  # Fuerza axial
        shear_forces.append(et[1])  # Fuerza cortante
        bending_moments.append(et[2])  # Momento flector

        element_stresses.append({
            "element": i + 1,
            "N": et[0],
            "V": et[1],
            "M": et[2]
        })

    # 8. Retornar resultados
    return {
        "displacements": displacements,
        "shear_forces": shear_forces,
        "bending_moments": bending_moments,
        "axial_forces": axial_forces,
        "reactions": reactions,
        "element_stresses": element_stresses
    }
