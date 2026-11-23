from pathlib import Path
import re
import skrf as rf
import matplotlib.pyplot as plt
import pandas as pd


def load_s2p_files(data_dir = Path("CRwoHC s2p data 20260924")):
    """ Carga todos los archivos .s2p en el directorio especificado y devuelve un diccionario de redes. """
    files_paths = sorted(data_dir.glob("*.s2p"))
    print(f"Found {len(files_paths)} files:")


    networks = {}

    for f in files_paths:
        print(f"  {f.name}")
        networks[f.stem] = rf.Network(f)

    return networks

def check_network_properties(ntwk):
    """ Imprime las propiedades de la red cargada ntwk. """
    print()
    print("Frequency points:", len(ntwk.f))
    print("Frequency range: {:.2f} GHz to {:.2f} GHz".format(ntwk.f[0]/1e9, ntwk.f[-1]/1e9))
    print("Number of ports:", ntwk.number_of_ports)
    print("S-parameters shape:", ntwk.s.shape)

def plot_s_parameters(ntwk):
    """ Grafica los parámetros S de la red cargada ntwk en diferentes formatos. """
    plt.figure(figsize=(12, 8))
    ntwk.plot_s_db()

    plt.figure(figsize=(12, 8))
    ntwk.plot_s_deg()
    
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


networks = load_s2p_files()
# Inspeccionando las propiedades de la red y graficando los parámetros S del primer archivo cargado
#iterator = iter(networks.values()) #Creando un iterador
#ntwk = next(iterator)
ntwk = networks['CRwoHC_S8p6_M10E90_5']
print(ntwk.name)
check_network_properties(ntwk)
plot_s_parameters(ntwk)
parsed_info = parse_key('CRwoHC_S8p6_ECALV8_2.s2p')
print(parsed_info)

metadata = build_metadata_table(networks)
display(metadata)
print("Total de datos:", len(metadata))
print(metadata["mixture"].value_counts(dropna=False))
print(metadata["vial_number"].value_counts(dropna=False).sort_index())