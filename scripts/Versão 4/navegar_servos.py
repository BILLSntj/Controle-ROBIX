import customtkinter as ctk

def deslocar_servo_direita(id_aba, aba_controle):
    """Move para o próximo slider (direita)"""
    id_slider = aba_controle[id_aba]["id_slider"]
    id_slider += 1
    if id_slider > 6:
        id_slider = 1
    aba_controle[id_aba]["id_slider"] = id_slider 
    
    _atualizar_highlight_slider(id_aba, aba_controle, id_slider)

def deslocar_servo_esquerda(id_aba, aba_controle):
    """Move para o slider anterior (esquerda)"""
    id_slider = aba_controle[id_aba]["id_slider"]
    id_slider -= 1
    if id_slider < 1:
        id_slider = 6
    aba_controle[id_aba]["id_slider"] = id_slider 
    
    _atualizar_highlight_slider(id_aba, aba_controle, id_slider)

def _atualizar_highlight_slider(id_aba, aba_controle, id_slider):
    """Atualiza o destaque visual com efeito glow"""
    servos = aba_controle[id_aba]["servos"]
    
    for i in range(6):
        if i + 1 == id_slider:
            # Efeito glow: borda grossa e cor mais vibrante
            servos[i].frame_slider.configure(
                border_color="#00ffff",
                border_width=3
            )
            # Aumenta ligeiramente a opacidade do elemento
            servos[i].label.configure(text_color="#ffffff")
            servos[i].label_valor.configure(text_color="#6af3f3")
        else:
            # Remove o destaque dos outros
            servos[i].frame_slider.configure(
                border_color="#020817",
                border_width=0
            )
            servos[i].label.configure(text_color="white")
            servos[i].label_valor.configure(text_color="white")

def subir_valor_slider(id_aba, aba_controle):
    """Aumenta o valor do slider selecionado"""
    id_slider = aba_controle[id_aba]["id_slider"]
    
    if id_slider == 0:
        return ["Seleção de Servo", "Selecione um servo primeiro com as setas."]
    
    servos = aba_controle[id_aba]["servos"]
    servo_atual = servos[id_slider - 1]
    
    novo_valor = int(servo_atual.slider.get()) + 1
    if novo_valor <= 180:
        servo_atual.slider.configure(state="normal")
        servo_atual.slider.set(novo_valor)
        servo_atual.slider.configure(state="disabled")
        servo_atual.atualizar_label_valor(novo_valor)

def descer_valor_slider(id_aba, aba_controle):
    """Diminui o valor do slider selecionado"""
    id_slider = aba_controle[id_aba]["id_slider"]
    
    if id_slider == 0:
        return ["Seleção de Servo", "Selecione um servo primeiro com as setas."]
    
    servos = aba_controle[id_aba]["servos"]
    servo_atual = servos[id_slider - 1]
    
    novo_valor = int(servo_atual.slider.get()) - 1
    if novo_valor >= 0:
        servo_atual.slider.configure(state="normal")
        servo_atual.slider.set(novo_valor)
        servo_atual.slider.configure(state="disabled")
        servo_atual.atualizar_label_valor(novo_valor)