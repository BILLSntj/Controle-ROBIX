import customtkinter as ctk
from customtkinter import CTkFrame, CTkLabel, CTkButton, CTkSlider
import comunicacao as com

cor_fundo = "#020817"
cor_texto = "white"

class Slider:
    def __init__(self, frame_servo, servo, id_servo, from_, to):
        self.id_servo = id_servo

        self.frame_slider = CTkFrame(frame_servo, fg_color=cor_fundo)
        self.frame_slider.pack(side="left", expand=True, fill="both", padx=10, pady=10)

        self.label = CTkLabel(self.frame_slider, text=servo,
                              font=("Arial", 11, "bold"), text_color=cor_texto)
        self.label.pack(side="top", pady=(10, 0))

        self.label_valor = CTkLabel(self.frame_slider, text="90°", 
                                   text_color=cor_texto, font=("Arial", 12))
        self.label_valor.pack(side="top")

        # Botão aumentar (velocidade normal)
        self.Button_low_speed = CTkButton(self.frame_slider,
                                         text="⇧⇧",
                                         width=50,
                                         height=30,
                                         command=lambda: self.ajustar_valor(3),
                                         fg_color="#0005FF",
                                         text_color=cor_texto)
        self.Button_low_speed.pack(side="top", anchor="center", pady=2)

        # Botão aumentar (velocidade lenta)
        self.Button_low = CTkButton(self.frame_slider,
                                   text="⇧",
                                   width=50,
                                   height=30,
                                   command=lambda: self.ajustar_valor(1),
                                   fg_color="#0005FF",
                                   text_color=cor_texto)
        self.Button_low.pack(side="top", anchor="center", pady=2)

        # Slider vertical
        self.slider = CTkSlider(self.frame_slider,
                               from_=from_,
                               to=to,
                               orientation="vertical",
                               state="disabled")
        self.slider.set(90)
        self.slider.pack(side="top", expand=True, fill="y", padx=10)

        # Botão diminuir (velocidade lenta)
        self.Button_hight = CTkButton(self.frame_slider,
                                     text="⇩",
                                     width=50,
                                     height=30,
                                     command=lambda: self.ajustar_valor(0),
                                     fg_color="#0005FF",
                                     text_color=cor_texto)
        self.Button_hight.pack(side="top", anchor="center", pady=2)

        # Botão diminuir (velocidade normal)
        self.Button_hight_speed = CTkButton(self.frame_slider,
                                           text="⇩⇩",
                                           width=50,
                                           height=30,
                                           command=lambda: self.ajustar_valor(2),
                                           fg_color="#0005FF",
                                           text_color=cor_texto)
        self.Button_hight_speed.pack(side="top", anchor="center", pady=2)

    def atualizar_label_valor(self, valor):
        """Atualiza o valor exibido e envia comando serial"""
        self.label_valor.configure(text=f"{valor}°")
        com.enviar_comando_serial(self.id_servo, valor)

    def ajustar_valor(self, tipo):
        """Ajusta o valor do slider baseado no tipo de botão"""
        valor_atual = int(self.slider.get())
        
        if tipo == 0:  # Diminuir 1
            novo_valor = valor_atual - 1
        elif tipo == 1:  # Aumentar 1
            novo_valor = valor_atual + 1
        elif tipo == 2:  # Diminuir 5
            novo_valor = valor_atual - 5
        elif tipo == 3:  # Aumentar 5
            novo_valor = valor_atual + 5

        if 0 <= novo_valor <= 180:
            self.slider.set(novo_valor)
            self.atualizar_label_valor(novo_valor)

class ToolTip:
    def __init__(self, widget, texto):
        self.widget = widget
        self.texto = texto
        self.tip_window = None
        self.widget.bind("<Enter>", self.show_tip)
        self.widget.bind("<Leave>", self.hide_tip)

    def show_tip(self, event=None):
        if self.tip_window or not self.texto:
            return
        
        x = self.widget.winfo_rootx() + 25
        y = self.widget.winfo_rooty() + 20
        
        self.tip_window = tw = ctk.CTkToplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.geometry(f"+{x}+{y}")
        
        label = CTkLabel(tw, text=self.texto, text_color="black",
                        fg_color="#ffffe0")
        label.pack(ipadx=5, ipady=5)

    def hide_tip(self, event=None):
        tw = self.tip_window
        self.tip_window = None
        if tw:
            tw.destroy()