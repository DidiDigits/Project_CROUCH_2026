from importlib.resources import files
from pathlib import Path
import skrf as rf
import matplotlib.pyplot as plt


def load_s2p_files(data_dir = Path("CRwoHC s2p data 20260924")):
    files = sorted(data_dir.glob("*.s2p"))
    print(f"Found {len(files)} files:")


    networks = {}

    for f in files:
        print(f"  {f.name}")
        networks[f.stem] = rf.Network(f)

    return networks

def check_network_properties(ntwk):
    print()
    print("Frequency points:", len(ntwk.f))
    print("Frequency range: {:.2f} GHz to {:.2f} GHz".format(ntwk.f[0]/1e9, ntwk.f[-1]/1e9))
    print("Number of ports:", ntwk.number_of_ports)
    print("S-parameters shape:", ntwk.s.shape)

def plot_s_parameters(ntwk):
    plt.figure(figsize=(12, 8))
    ntwk.plot_s_db()

    plt.figure(figsize=(12, 8))
    ntwk.plot_s_deg()
    
    plt.figure(figsize=(12, 8))
    ntwk.plot_s_smith()

    plt.show()

networks = load_s2p_files()
# Inspeccionando las propiedades de la red y graficando los parámetros S del primer archivo cargado
iterator = iter(networks.values()) #Creando un iterador
ntwk = next(iterator)
print(ntwk.name)
check_network_properties(ntwk)
plot_s_parameters(ntwk)
