from pathlib import Path
import numpy as np
import pandas as pd
import re
import skrf as rf
import matplotlib.pyplot as plt


def load_s2p_files(data_dir = Path("CRwoHC s2p data 20260924")):
    """ Carga todos los archivos .s2p en el directorio especificado y devuelve un diccionario de redes. """
    files_paths = sorted(data_dir.glob("*.s2p"))
    print(f"Se encontraron {len(files_paths)} archivos:")


    networks = {}

    for f in files_paths:
        #print(f"  {f.name}")
        networks[f.stem] = rf.Network(f)

    return networks

def check_network_properties(ntwk):
    """ Imprime las propiedades de la red cargada ntwk. """
    print()
    print("Puntos de frecuencia:", len(ntwk.f))
    print("Rango de frecuencia: {:.2f} GHz to {:.2f} GHz".format(ntwk.f[0]/1e9, ntwk.f[-1]/1e9))
    print("úmero de puertos:", ntwk.number_of_ports)
    print("Forma de parámetros S:", ntwk.s.shape)

def plot_s_parameters(ntwk):
    """ Grafica los parámetros S de la red cargada ntwk en diferentes formatos. """
    plt.figure(figsize=(12, 8))
    ntwk.plot_s_db()
    plt.xlabel("Frecuencia (GHz)")
    plt.ylabel("Magnitud de los parámetros S (dB)")

    plt.figure(figsize=(12, 8))
    ntwk.plot_s_deg()
    plt.xlabel("Frecuencia (GHz)")
    plt.ylabel("Fase de los parámetros S (grados)")

    plt.figure(figsize=(12, 8))
    ntwk.plot_s_smith()

    plt.show()

def mixture_vial_mapping():
    """ Crea un diccionario que mapea cada mezcla a su número de vial correspondiente. """
    mapping = {
        'M0E100': 0,
        'M10E90': 1,
        'M20E80': 2,
        'M30E70': 3,
        'M40E60': 4,
        'M50E50': 5,
        'M60E40': 6,
        'M70E30': 7,
        'M80E20': 8,
        'M90E10': 9,
        'M100E0': 10,
    }
    return mapping
    
def parse_key(name):
    """ Parsea el nombre de los archivos para extraer información relevante y crear los diccionarios de datos. """

    base_name = Path(name).stem
    parts = base_name.split('_')

    parsed = {
        'raw_name': base_name,
        'sensor_name': None,
        'separation': None,
        'mixture': None,
        'vial_number': None,
        'measurement_number': None,
        'is_calibration': False,
        'is_empty': False,
        'is_air': False,
    }

    if not parts:
        return parsed

    sensor_name = parts[0]
    separation = parts[1]
    mixture = parts[2]
    measurement_number = parts[3] if len(parts) > 3 else None

    parsed['sensor_name'] = sensor_name
    parsed['separation'] = separation
    parsed['measurement_number'] = measurement_number

    if 'CAL' in mixture:
        parsed['is_calibration'] = True
        if mixture.startswith('E'):
            parsed['mixture'] = 'E'
        elif mixture.startswith('M'):
            parsed['mixture'] = 'M'
        else:
            parsed['mixture'] = None

        vial_match = re.search(r'(\d+)$', mixture)
        parsed['vial_number'] = int(vial_match.group(1)) if vial_match else None

    elif 'EMPTY' in mixture:
        parsed['is_empty'] = True
        vial_match = re.search(r'(\d+)$', mixture)
        parsed['vial_number'] = int(vial_match.group(1)) if vial_match else None
        parsed['mixture'] = None

    elif 'NOSAMP' in mixture:
        parsed['is_air'] = True
        parsed['mixture'] = None
        parsed['vial_number'] = None

    else:
        vial_mapping = mixture_vial_mapping()
        parsed['mixture'] = mixture
        parsed['vial_number'] = vial_mapping.get(mixture)

    return parsed

def build_metadata_table(networks):
    """Construye una tabla con los metadatos de todos los archivos cargados."""

    records = []

    for name in networks.keys():
        parsed = parse_key(name)
        records.append(parsed)

    return pd.DataFrame(records)

def plot_s21_comparison(networks, conditions, f_min=2.40, f_max=2.55):
    """ Grafica la comparación de S21 para diferentes condiciones en un rango de frecuencia especificado. """

    colors = {
        "Vacio": "black",
        "Etanol": "red",
        "Metanol": "blue",
        "M50E50": "green"
    }

    plt.figure(figsize=(12, 7))

    for condition_name, condition_data in conditions.items():

        condition_data = condition_data.sort_values("measurement_number")

        for i, row in condition_data.iterrows():

            ntwk = networks[row["raw_name"]]

            frequency = ntwk.f / 1e9
            s21_db = ntwk.s_db[:, 1, 0]

            mask = (frequency >= f_min) & (frequency <= f_max)

            plt.plot(
                frequency[mask],
                s21_db[mask],
                color=colors[condition_name],
                alpha=0.45,
                linewidth=1,
                label=condition_name if i == condition_data.index[0] else None
            )

    plt.xlabel("Frecuencia (GHz)")
    plt.ylabel("Magnitud de S21 (dB)")
    plt.title("Comparación S21 - Vial 5")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.show()

def extract_resonance_parameters(ntwk, f_min=2.40, f_max=2.55):
    """ Extrae los parámetros de resonancia de la red cargada ntwk en un rango de frecuencia especificado. """
    # Frecuencia en GHz
    frequency = ntwk.f / 1e9

    # Magnitud de S21 en dB
    s21_db = ntwk.s_db[:, 1, 0]

    # Seleccionar la región de interés
    mask = (frequency >= f_min) & (frequency <= f_max)

    f = frequency[mask]
    s21 = s21_db[mask]

    # Encontrar el máximo de S21
    peak_index = np.argmax(s21)

    f0 = f[peak_index]
    s21_max = s21[peak_index]

    # Nivel de -3 dB respecto al máximo
    threshold = s21_max - 3

    # Buscar el cruce a la izquierda del máximo
    left_indices = np.where(s21[:peak_index] <= threshold)[0]

    # Buscar el cruce a la derecha del máximo
    right_indices = np.where(s21[peak_index + 1:] <= threshold)[0]

    if len(left_indices) == 0 or len(right_indices) == 0:
        return {
            "f0_GHz": f0,
            "S21_max_dB": s21_max,
            "bandwidth_GHz": np.nan,
            "Q_loaded": np.nan
        }

    left_index = left_indices[-1]
    right_index = peak_index + 1 + right_indices[0]

    # Interpolar los cruces de -3 dB
    f1 = np.interp(
        threshold,
        [s21[left_index], s21[left_index + 1]],
        [f[left_index], f[left_index + 1]]
    )

    f2 = np.interp(
        threshold,
        [s21[right_index], s21[right_index - 1]],
        [f[right_index], f[right_index - 1]]
    )

    bandwidth = f2 - f1

    Q_loaded = f0 / bandwidth

    return {
        "f0_GHz": f0,
        "S21_max_dB": s21_max,
        "f1_GHz": f1,
        "f2_GHz": f2,
        "bandwidth_GHz": bandwidth,
        "Q_loaded": Q_loaded
    }

def plot_resonance_parameters(ntwk, results):
    """ Grafica los parámetros de resonancia extraídos de la red cargada ntwk. """
    frequency = ntwk.f / 1e9
    s21_db = ntwk.s_db[:, 1, 0]

    f0 = results["f0_GHz"]
    f1 = results["f1_GHz"]
    f2 = results["f2_GHz"]
    s21_max = results["S21_max_dB"]

    threshold = s21_max - 3

    plt.figure(figsize=(10, 6))

    plt.plot(frequency, s21_db, label="S21 original")

    plt.axvline(f0, color="red", linestyle="--",
                label=f"f0 = {f0:.5f} GHz")

    plt.axvline(f1, color="green", linestyle=":")
    plt.axvline(f2, color="green", linestyle=":")

    plt.axhline(threshold, color="black", linestyle="--",
                label="-3 dB")

    plt.xlim(2.40, 2.55)
    plt.xlabel("Frequency (GHz)")
    plt.ylabel("S21 (dB)")
    plt.title("Resonance Parameters Extraction")
    plt.legend()
    plt.grid(alpha=0.3)

    plt.show()

def calculate_condition_parameters(networks, conditions):
    """ Calcula los parámetros de resonancia para cada condición y devuelve un DataFrame con los resultados. """
    records = []

    for condition_name, condition_data in conditions.items():

        for _, row in condition_data.iterrows():

            ntwk = networks[row["raw_name"]]

            results = extract_resonance_parameters(ntwk)

            record = {
                "raw_name": row["raw_name"],
                "sensor_name": row["sensor_name"],
                "separation": row["separation"],
                "condition": condition_name,
                "mixture": row["mixture"],
                "vial_number": row["vial_number"],
                "measurement_number": row["measurement_number"],
                "methanol_pct": get_methanol_concentration(row["mixture"]),
                **results
            }

            records.append(record)

    return pd.DataFrame(records)

def plot_parameter_distribution(data, parameter, ylabel, title):
    """ Grafica la distribución de un parámetro específico para diferentes condiciones. """

    conditions_order = ["Vacio", "Etanol", "Metanol", "M50E50"]

    plt.figure(figsize=(10, 6))

    for position, condition in enumerate(conditions_order):

        values = data.loc[
            data["condition"] == condition,
            parameter
        ].dropna()

        # Pequeño desplazamiento horizontal para visualizar
        # individualmente las mediciones
        offsets = np.linspace(-0.12, 0.12, len(values))

        plt.scatter(
            position + offsets,
            values,
            alpha=0.65,
            label=condition if position == 0 else None
        )

        # Media y desviación estándar
        mean = values.mean()
        std = values.std()

        plt.errorbar(
            position,
            mean,
            yerr=std,
            fmt="D",
            color="black",
            capsize=5,
            markersize=7,
            zorder=3
        )

    plt.xticks(
        range(len(conditions_order)),
        conditions_order
    )

    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.show()

def get_methanol_concentration(mixture):
    """ Devuelve la concentración de metanol en porcentaje a partir del nombre de la mezcla. """
    if mixture is None or pd.isna(mixture):
        return np.nan

    if mixture.startswith("M") and "E" in mixture:
        match = re.search(r"M(\d+)E", mixture)

        if match:
            return int(match.group(1))

    return np.nan

def classify_condition(row):
    """ Clasifica la condición de la medición basada en los metadatos. """
    if row["is_empty"]:
        return "Vacio"

    if row["is_calibration"]:
        if row["mixture"] == "E":
            return "Etanol_ref"
        elif row["mixture"] == "M":
            return "Metanol_ref"

    if pd.notna(row["mixture"]):
        return "Mezcla"

    if row["is_air"]:
        return "No_vial"

    return "Other"

def build_feature_table(networks, metadata):
    """ Construye una tabla de características a partir de las redes y los metadatos. """
    records = []

    for _, row in metadata.iterrows():

        ntwk = networks[row["raw_name"]]

        results = extract_resonance_parameters(ntwk)

        record = {
            "raw_name": row["raw_name"],
            "sensor_name": row["sensor_name"],
            "separation": row["separation"],
            "condition": row["condition"],
            "mixture": row["mixture"],
            "vial_number": row["vial_number"],
            "measurement_number": row["measurement_number"],
            "methanol_pct": get_methanol_concentration(row["mixture"]),
            **results
        }

        records.append(record)

    return pd.DataFrame(records)

def plot_calibration_by_vial(data, parameter, ylabel, title):
    """ Grafica la distribución de un parámetro específico para las condiciones de calibración (Etanol y Metanol) por número de vial. """
    fig, ax = plt.subplots(figsize=(12, 6))

    conditions = ["Etanol_ref", "Metanol_ref"]
    colors = ["tab:blue", "tab:orange"]
    offsets = [-0.12, 0.12]

    for condition, color, offset in zip(conditions, colors, offsets):
        subset = data[data["condition"] == condition]

        for vial in sorted(subset["vial_number"].unique()):
            values = subset.loc[
                subset["vial_number"] == vial, parameter
            ]

            x = vial + offset

            # Mediciones individuales
            ax.scatter(
                np.full(len(values), x),
                values,
                color=color,
                alpha=0.45,
                s=35
            )

            # Media y desviación estándar
            mean = values.mean()
            std = values.std()

            ax.errorbar(
                x, mean,
                yerr=std,
                fmt="o",
                color=color,
                markersize=7,
                capsize=4,
                elinewidth=1.5
            )

    ax.set_xlabel("Número de vial")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_xticks(range(11))
    ax.grid(axis="y", alpha=0.3)

    ax.plot([], [], "o", color="tab:blue", label="Etanol puro")
    ax.plot([], [], "o", color="tab:orange", label="Metanol puro")
    ax.legend()

    plt.tight_layout()
    plt.show()

def plot_mixture_by_concentration(data, parameter, ylabel, title):
    fig, ax = plt.subplots(figsize=(11, 6))

    concentrations = sorted(data["methanol_pct"].unique())

    for concentration in concentrations:
        values = data.loc[
            data["methanol_pct"] == concentration,
            parameter
        ]

        ax.scatter(
            np.full(len(values), concentration),
            values,
            alpha=0.5,
            s=35
        )

        mean = values.mean()
        std = values.std()

        ax.errorbar(
            concentration,
            mean,
            yerr=std,
            fmt="o",
            color="black",
            markersize=7,
            capsize=4
        )

    ax.set_xlabel("Concentración de metanol (%)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_xticks(concentrations)
    ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.show()
