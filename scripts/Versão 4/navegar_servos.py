import tkinter as tk


def deslocar_servo_direita(id_aba, aba_controle):
    id_slider = aba_controle[id_aba]["id_slider"]
    id_slider += 1
    if id_slider > 6:
        id_slider = 1
    aba_controle[id_aba]["id_slider"] = id_slider 

    servos = aba_controle[id_aba]["servos"]

    if id_slider == 1:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 2:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 3:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 4:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 5:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 6:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)

def deslocar_servo_esquerda(id_aba, aba_controle):
    id_slider = aba_controle[id_aba]["id_slider"]
    id_slider -= 1
    if id_slider < 1:
        id_slider = 6
    aba_controle[id_aba]["id_slider"] = id_slider 

    servos = aba_controle[id_aba]["servos"]
    
    if id_slider == 1:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 2:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 3:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 4:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 5:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 6:
        for i in range(0,6):
            if i+1 == id_slider:
                servos[i].frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
            else:
                servos[i].frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)

def subir_valor_slider(id_aba, aba_controle):
    id_slider = aba_controle[id_aba]["id_slider"]
    if id_slider == 0:
        return ["Seleção de Servo", "Selecione um servo primeiro."]
    
    # id_slider 1 corresponde ao servos[0], então o índice é id_slider - 1
    servos = aba_controle[id_aba]["servos"]
    servo_atual = servos[id_slider - 1]
    
    novo_valor = int(servo_atual.slider.get()) - 1
    if novo_valor >= 0:
        servo_atual.slider.config(state="normal")
        servo_atual.slider.set(novo_valor)
        servo_atual.slider.config(state="disabled")
        servo_atual.atualizar_label_valor(novo_valor)

def descer_valor_slider(id_aba, aba_controle):
    id_slider = aba_controle[id_aba]["id_slider"]
    if id_slider == 0:
        return ["Seleção de Servo", "Selecione um servo primeiro."]
    
    servos = aba_controle[id_aba]["servos"]
    servo_atual = servos[id_slider - 1]
    
    novo_valor = servo_atual.slider.get() + 1
    if novo_valor <= 180:
        servo_atual.slider.config(state="normal")
        servo_atual.slider.set(novo_valor)
        servo_atual.slider.config(state="disabled")
        servo_atual.atualizar_label_valor(novo_valor)
