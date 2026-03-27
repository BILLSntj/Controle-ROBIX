import tkinter as tk
import os

# Dicionário global para guardar as imagens e evitar que o Garbage Collector as apague
cache_icones = {}

def carregar_icones():
    global cache_icones
    pasta_assets = "img" # Certifique-se de que a pasta existe
    
    # Lista de nomes que você salvou (sem a extensão .png)
    nomes = ["new", "save", "open", "simulation", "loop_txt", 
             "record", "convert", "upload", "play", "stop", "verificar"]
    
    for nome in nomes:
        caminho = os.path.join(pasta_assets, f"{nome}.png")
        if os.path.exists(caminho):
            # Carrega e guarda no dicionário
            cache_icones[nome] = tk.PhotoImage(file=caminho)
            if nome == "record":
              cache_icones[nome] = cache_icones[nome].subsample(20, 20)
            else:
              cache_icones[nome] = cache_icones[nome].subsample(25, 25)
            
        else:
            print(f"Aviso: Ícone {nome} não encontrado em {caminho}")
            
    return cache_icones