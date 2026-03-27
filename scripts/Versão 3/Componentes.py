import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import comunicacao as com
import customtkinter as ctk

cor_fundo = "#020817"
cor_texto = "white"



# Classe para criar os sliders de controle dos servos (Nome, Slider e Botão de Enviar)
class Slider:

    def __init__(self, frame_servo, servo, id_servo, from_, to):

        self.id_servo = id_servo


        self.frame_slider = tk.Frame(frame_servo, background=cor_fundo)

        self.frame_slider.pack(side="left",expand=True, fill="both", padx=10, pady=10)

        self.label = tk.Label(self.frame_slider, text=servo,

                              font= ("Arial", 11, "bold"),bg=cor_fundo, fg=cor_texto)

        self.label.pack(side="top", pady=(10,0))


        self.label_valor = tk.Label(self.frame_slider, text="90°", bg=cor_fundo, fg=cor_texto, font=("Arial", 12))

        self.label_valor.pack(side="top")


        self.img_button = tk.PhotoImage(file=("img//seta_dupla_cima_2-Photoroom.png"))

        self.Button_low_speed = tk.Button(self.frame_slider,

                                bg="#0005FF", fg=cor_texto, image=self.img_button,

                                activebackground="#93BAFA", font=("Arial", 11),

                                width=25, height=25,anchor="center",

                                command=lambda: self.ajustar_valor(3))

        self.Button_low_speed.image = self.img_button # Mantém uma referência para evitar que a imagem seja coletada pelo garbage collector

        self.Button_low_speed.pack(side="top", anchor="center", pady=2)


        self.img_button_low = tk.PhotoImage(file=("img//seta_cima_2-Photoroom.png"))  

        self.Button_low = tk.Button(self.frame_slider,

                                bg="#0005FF", fg="white", image=self.img_button_low,

                                activebackground="#93BAFA", font=("Arial", 11),

                                width=25, height=25,anchor="center",

                                command=lambda: self.ajustar_valor(1))

        self.Button_low.image = self.img_button_low # Mantém uma referência para evitar que a imagem seja coletada pelo garbage collector

        self.Button_low.pack(side="top", anchor="center", pady=2)


        self.slider = tk.Scale(

            self.frame_slider,

            from_=from_,

            to=to,

            orient="vertical",

            showvalue=False,          # Esconde o valor padrão do slider

            length=150,             # Tamanho em pixels

            width=27,

            troughcolor="#50B3FA",    # Cor da trilha (cinza claro)

            bg="#040255",             # Cor do fundo do widget (mesma da janela)

            activebackground="#D6EEFF",

            highlightthickness=0,

            relief="flat",

            state="disabled"

        )

        self.slider.config(state="normal") # Habilita o slider para permitir a configuração do valor inicial

        self.slider.set(90) # Valor inicial

        self.slider.config(state="disabled") # Desabilita o slider para evitar que o usuário mova manualmente e perca a precisão do ajuste fino

        self.slider.pack(side="top", expand=True, fill="y")


        self.img_button_high = tk.PhotoImage(file=("img//seta_baixo_2-Photoroom.png"))

        self.Button_hight = tk.Button(self.frame_slider, image=self.img_button_high,

                                bg="#0005FF", fg="white",

                                activebackground="#93BAFA", font=("Arial", 11),

                                width=25, height=25,anchor="center",

                                command=lambda: self.ajustar_valor(0))

        self.Button_hight.image = self.img_button_high # Mantém uma referência para evitar que a imagem seja coletada pelo garbage collector

        self.Button_hight.pack(side="top", anchor="center", pady=2)


        self.img_button_high_speed = tk.PhotoImage(file=("img//seta_dupla_baixo_2-Photoroom.png"))

        self.Button_hight_speed = tk.Button(self.frame_slider, image=self.img_button_high_speed,

                                bg="#0005FF", fg="white",

                                activebackground="#93BAFA", font=("Arial", 11),

                                width=25, height=25,anchor="center",

                                command=lambda: self.ajustar_valor(2))

        self.Button_hight_speed.image = self.img_button # Mantém uma referência para evitar que a imagem seja coletada pelo garbage collector

        self.Button_hight_speed.pack(side="top", anchor="center", pady=2)


    # Função para atualizar texto do valor do slider

    def atualizar_label_valor(self, valor):

        # Atualiza o texto numérico para você não perder a leitura do ângulo

        self.label_valor.config(text=f"{valor}°")

        com.enviar_comando_serial(self.id_servo, valor) # Envia o comando serial para o Arduino toda vez que o slider for movido, usando o id do servo e o valor atual do slider


    def ajustar_valor(self, valor):

        if valor == 0:

            novo_valor = self.slider.get() + 1

        elif valor == 1:

            novo_valor = self.slider.get() - 1

        elif valor == 2:

            novo_valor = self.slider.get() + 5

        elif valor == 3:

            novo_valor = self.slider.get() - 5

           

        if 0 <= novo_valor <= 180: # Verifica se o novo valor está dentro do intervalo permitido (0 a 180 graus)

            self.slider.config(state="normal") # Habilita o slider para permitir a atualização do valor

            self.slider.set(novo_valor) # Atualiza o valor do slider para o novo

            self.slider.config(state="disabled") # Desabilita o slider novamente para evitar que o usuário mova manualmente e perca a precisão do ajuste fino

            self.atualizar_label_valor(novo_valor) # Atualiza o texto do valor do slider e envia o comando serial para o Arduino com o novo valor

   

    # Função para atualizar texto do valor do slider

    def atualizar_label_valor(self, valor):
        # Atualiza o texto numérico para você não perder a leitura do ângulo
        self.label_valor.config(text=f"{valor}°")
        com.enviar_comando_serial(self.id_servo, valor) # Envia o comando serial para o Arduino toda vez que o slider for movido, usando o id do servo e o valor atual do slider 
        
class ToolTip:
    def __init__(self, widget, texto):
        self.widget = widget
        self.texto = texto
        self.tip_window = None
        # Vincula os eventos do mouse
        self.widget.bind("<Enter>", self.show_tip)
        self.widget.bind("<Leave>", self.hide_tip)

    def show_tip(self, event=None):
        if self.tip_window or not self.texto:
            return
        # Calcula a posição para a dica aparecer
        x, y, cx, cy = self.widget.bbox("insert")
        x = x + self.widget.winfo_rootx() + 25
        y = y + self.widget.winfo_rooty() + 20
        
        # Cria a janelinha (Toplevel) sem bordas do Windows
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True) # Remove botões de fechar/minimizar
        tw.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(tw, text=self.texto, justify='left',
                         background="#ffffe0", relief='solid', borderwidth=1,
                         font=("tahoma", "8", "normal"))
        label.pack(ipadx=1)

    def hide_tip(self, event=None):
        tw = self.tip_window
        self.tip_window = None
        if tw:
            tw.destroy()