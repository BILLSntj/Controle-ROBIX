import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D
import numpy as np
import math

class DesenhoBraco3D:
    """Desenha o braço em 3D com rotações corretas - OTIMIZADO"""
    
    def __init__(self, frame_pai, tamanho=300):
        self.frame = ctk.CTkFrame(frame_pai, fg_color="#020817", border_color="#808080",
                                  border_width=1, corner_radius=8)
        self.frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        
        # Frame para controles
        f_controles = ctk.CTkFrame(self.frame, fg_color="#020817")
        f_controles.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(f_controles, text="Controles:", text_color="white").pack(side="left", padx=5)
        ctk.CTkButton(f_controles, text="Reset View", width=60, command=self._reset_view).pack(side="left", padx=2)
        
        # Cria figura Matplotlib
        self.fig = Figure(figsize=(5, 5), dpi=80, facecolor="#020817", edgecolor="none")
        self.ax = self.fig.add_subplot(111, projection='3d', facecolor="#1a1a1a")
        
        # Canvas para Matplotlib
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)
        
        # Variáveis de rotação
        self.elev = 20
        self.azim = 45
        
        # Limites dos eixos
        self.xlim = [-12, 12]
        self.ylim = [-12, 12]
        self.zlim = [-5, 20]
        
        # Centro para pan
        self.x_center = 0
        self.y_center = 0
        self.z_center = 7.5
        
        # Parâmetros
        self.comprimento_segmento = 5
        self.comprimento_garra = 3
        self.largura_garra = 2
        
        # Ângulos
        self.angulo_tronco = 0
        self.angulo_ombro = 0
        self.angulo_cotovelo = 0
        self.angulo_punho_v = 0
        self.angulo_punho_r = 0
        self.angulo_garra = 0
        
        # Variáveis de controle
        self.pressed = False
        self.xpress = None
        self.ypress = None
        self.mode = "rotate"
        
        # Cache para otimização
        self.última_view = None
        self.precisa_redraw = True
        
        # Conecta eventos
        self.canvas.mpl_connect('button_press_event', self._on_press)
        self.canvas.mpl_connect('button_release_event', self._on_release)
        self.canvas.mpl_connect('motion_notify_event', self._on_motion)
        self.canvas.mpl_connect('scroll_event', self._on_scroll)
    
    def _reset_view(self):
        """Reseta a visualização para padrão"""
        self.elev = 20
        self.azim = 45
        self.xlim = [-12, 12]
        self.ylim = [-12, 12]
        self.zlim = [-5, 20]
        self.x_center = 0
        self.y_center = 0
        self.z_center = 7.5
        self.precisa_redraw = True
        self.desenhar_3d()
    
    def _on_press(self, event):
        """Detecta pressão do mouse"""
        if event.inaxes != self.ax:
            return
        
        self.pressed = True
        self.xpress = event.xdata
        self.ypress = event.ydata
        
        # Botão esquerdo = rotação, Botão direito = pan
        self.mode = "rotate" if event.button == 1 else "pan"
    
    def _on_release(self, event):
        """Detecta liberação do mouse"""
        self.pressed = False
        self.xpress = None
        self.ypress = None
    
    def _on_motion(self, event):
        """Detecta movimento do mouse"""
        if not self.pressed or event.inaxes != self.ax:
            return
        
        if event.xdata is None or event.ydata is None:
            return
        
        if self.xpress is None or self.ypress is None:
            return
        
        dx = event.xdata - self.xpress
        dy = event.ydata - self.ypress
        
        if self.mode == "rotate":
            # Rotação
            self.azim += dx * 2
            self.elev += dy * 2
            
            # Limita ângulos
            self.elev = max(-90, min(90, self.elev))
            self.azim = self.azim % 360
        
        else:  # pan
            # Movimento dos eixos
            scale_x = (self.xlim[1] - self.xlim[0]) / 10
            scale_y = (self.ylim[1] - self.ylim[0]) / 10
            
            self.x_center -= dx * scale_x
            self.y_center += dy * scale_y
            
            # Atualiza limites
            x_range = self.xlim[1] - self.xlim[0]
            y_range = self.ylim[1] - self.ylim[0]
            
            self.xlim = [self.x_center - x_range / 2, self.x_center + x_range / 2]
            self.ylim = [self.y_center - y_range / 2, self.y_center + y_range / 2]
        
        # Atualiza posição
        self.xpress = event.xdata
        self.ypress = event.ydata
        
        # Atualiza apenas a câmera (rápido)
        self._update_view_only()
    
    def _on_scroll(self, event):
        """Detecta scroll do mouse para zoom"""
        if event.inaxes != self.ax:
            return
        
        scale_factor = 0.85 if event.button == 'up' else 1.15
        
        # Calcula novos limites
        x_range = self.xlim[1] - self.xlim[0]
        y_range = self.ylim[1] - self.ylim[0]
        z_range = self.zlim[1] - self.zlim[0]
        
        new_x_range = x_range * scale_factor
        new_y_range = y_range * scale_factor
        new_z_range = z_range * scale_factor
        
        # Atualiza limites
        self.xlim = [self.x_center - new_x_range / 2, self.x_center + new_x_range / 2]
        self.ylim = [self.y_center - new_y_range / 2, self.y_center + new_y_range / 2]
        self.zlim = [self.z_center - new_z_range / 2, self.z_center + new_z_range / 2]
        
        self._update_view_only()
    
    def _update_view_only(self):
        """Atualiza apenas a câmera (MUITO RÁPIDO)"""
        try:
            self.ax.set_xlim(self.xlim)
            self.ax.set_ylim(self.ylim)
            self.ax.set_zlim(self.zlim)
            self.ax.view_init(elev=self.elev, azim=self.azim)
            self.canvas.draw_idle()
        except:
            pass
    
    def atualizar_angulos(self, angulo_tronco, angulo_ombro, angulo_cotovelo,
                          angulo_punho_v, angulo_punho_r, angulo_garra):
        """Atualiza os ângulos e redesenha"""
        self.angulo_tronco = angulo_tronco
        self.angulo_ombro = angulo_ombro
        self.angulo_cotovelo = angulo_cotovelo
        self.angulo_punho_v = angulo_punho_v
        self.angulo_punho_r = angulo_punho_r
        self.angulo_garra = angulo_garra
        self.precisa_redraw = True
        self.desenhar_3d()
    
    def desenhar_3d(self):
        """Desenha o braço em 3D"""
        try:
            if not self.precisa_redraw:
                return
            
            self.ax.clear()
            
            # Origem
            origem = np.array([0, 0, 7])

            self._desenhar_segmento(np.array([0, 0, 0]), np.array([0, 0, 7]), "#ff0000")  # Eixo X
            
            # ===== SEGMENTO 1: TRONCO =====
            angulo_tronco_rad = math.radians(self.angulo_tronco)
            direcao_xy_tronco = np.array([
                math.cos(angulo_tronco_rad),
                math.sin(angulo_tronco_rad),
                0
            ])
            pos1 = origem + self.comprimento_segmento * direcao_xy_tronco
            self._desenhar_segmento(origem, pos1, "#ff6600")
            
            # ===== SEGMENTO 2: OMBRO =====
            angulo_ombro_abs = self.angulo_tronco + self.angulo_ombro - 90
            angulo_ombro_rad = math.radians(angulo_ombro_abs)
            direcao_xy_ombro = np.array([
                math.cos(angulo_ombro_rad),
                math.sin(angulo_ombro_rad),
                0
            ])
            pos2 = pos1 + self.comprimento_segmento * direcao_xy_ombro
            self._desenhar_segmento(pos1, pos2, "#00ff00")
            
            # ===== SEGMENTO 3: COTOVELO =====
            angulo_cotovelo_rad = math.radians(self.angulo_cotovelo) - math.radians(90)
            direcao_xy_cotovelo = direcao_xy_ombro
            pos3 = pos2 + np.array([
                self.comprimento_segmento * math.cos(angulo_cotovelo_rad) * direcao_xy_cotovelo[0],
                self.comprimento_segmento * math.cos(angulo_cotovelo_rad) * direcao_xy_cotovelo[1],
                self.comprimento_segmento * math.sin(angulo_cotovelo_rad)
            ])
            self._desenhar_segmento(pos2, pos3, "#ffff00")
            
            # ===== SEGMENTO 4: PUNHO V =====
            angulo_punho_v_rad = math.radians(self.angulo_punho_v) - math.radians(90)
            direcao_xy_punho_v = direcao_xy_cotovelo
            pos_pv = pos3 + np.array([
                self.comprimento_segmento * 0.7 * math.cos(angulo_punho_v_rad) * direcao_xy_punho_v[0],
                self.comprimento_segmento * 0.7 * math.cos(angulo_punho_v_rad) * direcao_xy_punho_v[1],
                self.comprimento_segmento * 0.7 * math.sin(angulo_punho_v_rad)
            ])
            self._desenhar_segmento(pos3, pos_pv, "#ff6600")
            
            # ===== GARRA =====
            garra_base = pos_pv
            direcao_punho_v = np.array([
                math.cos(angulo_punho_v_rad) * direcao_xy_punho_v[0],
                math.cos(angulo_punho_v_rad) * direcao_xy_punho_v[1],
                math.sin(angulo_punho_v_rad)
            ])
            
            angulo_pr_rad = math.radians(self.angulo_punho_r)
            abertura = (self.angulo_garra / 180.0) * self.largura_garra
            
            # Dedo 1
            offset_dedo1 = -(self.largura_garra / 2 - abertura / 2)
            dedo1_x = garra_base[0] + offset_dedo1 * math.cos(angulo_pr_rad)
            dedo1_y = garra_base[1] + offset_dedo1 * math.sin(angulo_pr_rad)
            dedo1_base = np.array([dedo1_x, dedo1_y, garra_base[2]])
            dedo1_ponta = dedo1_base + self.comprimento_garra * direcao_punho_v
            
            self._desenhar_segmento(garra_base, dedo1_base, "#ffaa00")
            self._desenhar_segmento(dedo1_base, dedo1_ponta, "#00ffff")
            
            # Dedo 2
            offset_dedo2 = (self.largura_garra / 2 - abertura / 2)
            dedo2_x = garra_base[0] + offset_dedo2 * math.cos(angulo_pr_rad)
            dedo2_y = garra_base[1] + offset_dedo2 * math.sin(angulo_pr_rad)
            dedo2_base = np.array([dedo2_x, dedo2_y, garra_base[2]])
            dedo2_ponta = dedo2_base + self.comprimento_garra * direcao_punho_v
            
            self._desenhar_segmento(garra_base, dedo2_base, "#ffaa00")
            self._desenhar_segmento(dedo2_base, dedo2_ponta, "#00ffff")
            
            # ===== EIXOS =====
            self.ax.set_xlabel('X', color='#ff0000', fontsize=10, fontweight='bold')
            self.ax.set_ylabel('Y', color='#00ff00', fontsize=10, fontweight='bold')
            self.ax.set_zlabel('Z', color='#0000ff', fontsize=10, fontweight='bold')
            
            self.ax.tick_params(axis='x', colors='#ff0000', labelsize=8)
            self.ax.tick_params(axis='y', colors='#00ff00', labelsize=8)
            self.ax.tick_params(axis='z', colors='#0000ff', labelsize=8)
            
            # Limites
            self.ax.set_xlim(self.xlim)
            self.ax.set_ylim(self.ylim)
            self.ax.set_zlim(self.zlim)
            
            # Planos
            self.ax.xaxis.pane.fill = False
            self.ax.yaxis.pane.fill = False
            self.ax.zaxis.pane.fill = False
            
            self.ax.xaxis.pane.set_edgecolor('#ff0000')
            self.ax.yaxis.pane.set_edgecolor('#00ff00')
            self.ax.zaxis.pane.set_edgecolor('#0000ff')
            
            self.ax.grid(True, alpha=0.2)
            self.ax.view_init(elev=self.elev, azim=self.azim)
            
            self.canvas.draw_idle()
            self.precisa_redraw = False
            
        except:
            pass
    
    def _desenhar_segmento(self, ponto_inicio, ponto_fim, cor):
        """Desenha um segmento do braço"""
        x = [ponto_inicio[0], ponto_fim[0]]
        y = [ponto_inicio[1], ponto_fim[1]]
        z = [ponto_inicio[2], ponto_fim[2]]
        
        self.ax.plot(x, y, z, color=cor, linewidth=4)
        self.ax.scatter(ponto_fim[0], ponto_fim[1], ponto_fim[2], 
                       color=cor, s=50, alpha=0.8)