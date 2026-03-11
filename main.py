import cv2
import mediapipe as mp
import time
import numpy as np

class VisionKeyboard:
    def __init__(self):
        # Configuração da câmera
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        # Verificar se a câmera abriu corretamente
        if not self.cap.isOpened():
            raise Exception("Erro: Não foi possível abrir a câmera")
        
        # Configuração do MediaPipe
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles
        
        # Variáveis de estado
        self.texto = ""
        self.estado_dedo = {}
        self.pos_anterior = {}
        self.animacao = {}
        self.ultimo_clique = {}
        self.cooldown = 0.3  # Tempo de cooldown entre cliques
        
        # Layout do teclado
        self.layout = [
            ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
            ["A", "S", "D", "F", "G", "H", "J", "K", "L", "Ç"],
            ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "?"],
            ["SPACE", "BACK", "CLEAR", "ENTER"]
        ]
        
        self.teclas = []
        self.gerar_teclado()
        
        # Cores
        self.COR_FUNDO = (40, 40, 40)
        self.COR_TECLA = (255, 255, 255)
        self.COR_TECLA_ATIVA = (0, 200, 255)
        self.COR_BORDA = (0, 0, 0)
        self.COR_EDITOR_FUNDO = (240, 240, 240)
        self.COR_EDITOR_BORDA = (90, 90, 255)
        self.COR_TEXTO = (0, 0, 0)
        self.COR_DEDO = (0, 255, 0)
        
        # Controle de FPS
        self.fps = 0
        self.tempo_anterior = time.time()
        
    def gerar_teclado(self):
        """Gera as posições das teclas na tela"""
        self.teclas.clear()
        
        # Ajuste de posição baseado no tamanho da tela
        offset_x = 100
        offset_y = 400
        largura_tecla = 70
        altura_tecla = 60
        espacamento = 10
        
        for i, linha in enumerate(self.layout):
            # Centralizar cada linha
            largura_linha = len(linha) * (largura_tecla + espacamento) - espacamento
            inicio_x = offset_x + (1280 - offset_x * 2 - largura_linha) // 2
            
            for j, tecla in enumerate(linha):
                x = inicio_x + j * (largura_tecla + espacamento)
                y = offset_y + i * (altura_tecla + espacamento)
                
                w = largura_tecla
                h = altura_tecla
                
                # Teclas especiais
                if tecla == "SPACE":
                    w = largura_tecla * 5
                elif tecla in ["BACK", "CLEAR", "ENTER"]:
                    w = largura_tecla * 2
                
                self.teclas.append({
                    'texto': tecla,
                    'x': x,
                    'y': y,
                    'w': w,
                    'h': h,
                    'ativa': False,
                    'ultimo_clique': 0
                })
    
    def desenhar_editor(self, frame):
        """Desenha a área do editor de texto"""
        h, w = frame.shape[:2]
        
        # Fundo do editor
        cv2.rectangle(frame, (200, 100), (1080, 250), self.COR_EDITOR_FUNDO, -1)
        
        # Borda superior colorida
        cv2.rectangle(frame, (200, 100), (1080, 140), self.COR_EDITOR_BORDA, -1)
        
        # Título
        cv2.putText(frame, "Vision Keyboard - Editor", (210, 130),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Texto digitado (com quebra de linha)
        linhas_texto = []
        texto_temp = self.texto
        while len(texto_temp) > 0:
            if len(texto_temp) > 50:
                linhas_texto.append(texto_temp[:50])
                texto_temp = texto_temp[50:]
            else:
                linhas_texto.append(texto_temp)
                texto_temp = ""
        
        for i, linha in enumerate(linhas_texto[-3:]):  # Mostrar últimas 3 linhas
            y_pos = 200 + i * 40
            cv2.putText(frame, linha, (220, y_pos),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.9, self.COR_TEXTO, 2)
        
        # Cursor piscante
        if int(time.time() * 2) % 2 == 0:
            cursor_x = 220 + cv2.getTextSize(self.texto[-20:] if self.texto else "", 
                                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)[0][0]
            cv2.line(frame, (cursor_x, 190), (cursor_x, 230), (0, 0, 255), 2)
    
    def desenhar_teclado(self, frame):
        """Desenha o teclado virtual"""
        agora = time.time()
        
        for tecla in self.teclas:
            x, y, w, h = tecla['x'], tecla['y'], tecla['w'], tecla['h']
            
            # Cor da tecla (animação de clique)
            if tecla['texto'] in self.animacao and agora - self.animacao[tecla['texto']] < 0.15:
                cor = self.COR_TECLA_ATIVA
            else:
                cor = self.COR_TECLA
            
            # Desenhar tecla
            cv2.rectangle(frame, (x, y), (x + w, y + h), cor, -1)
            cv2.rectangle(frame, (x, y), (x + w, y + h), self.COR_BORDA, 2)
            
            # Texto da tecla
            if tecla['texto'] == "SPACE":
                texto_tecla = "Espaço"
            elif tecla['texto'] == "BACK":
                texto_tecla = "← Apagar"
            elif tecla['texto'] == "CLEAR":
                texto_tecla = "Limpar"
            elif tecla['texto'] == "ENTER":
                texto_tecla = "Enter"
            else:
                texto_tecla = tecla['texto']
            
            # Ajustar tamanho do texto para teclas grandes
            if tecla['w'] > 100:
                tamanho_fonte = 0.6
            else:
                tamanho_fonte = 0.7
            
            # Centralizar texto na tecla
            (text_w, text_h), _ = cv2.getTextSize(texto_tecla, cv2.FONT_HERSHEY_SIMPLEX, tamanho_fonte, 2)
            text_x = x + (w - text_w) // 2
            text_y = y + (h + text_h) // 2
            
            cv2.putText(frame, texto_tecla, (text_x, text_y),
                       cv2.FONT_HERSHEY_SIMPLEX, tamanho_fonte, self.COR_TEXTO, 2)
    
    def processar_clique(self, id_dedo, x, y, dy):
        """Processa a detecção de cliques nas teclas"""
        agora = time.time()
        
        # Verificar cooldown por dedo
        if id_dedo in self.ultimo_clique:
            if agora - self.ultimo_clique[id_dedo] < self.cooldown:
                return
        
        estado = self.estado_dedo.get(id_dedo, "livre")
        
        for tecla in self.teclas:
            tx, ty, tw, th = tecla['x'], tecla['y'], tecla['w'], tecla['h']
            
            if tx < x < tx + tw and ty < y < ty + th:
                
                if estado == "livre" and dy > 25:  # Movimento para baixo
                    self.estado_dedo[id_dedo] = "descendo"
                    
                elif estado == "descendo" and dy < -10:  # Movimento para cima (clique)
                    self.estado_dedo[id_dedo] = "livre"
                    self.animacao[tecla['texto']] = agora
                    self.ultimo_clique[id_dedo] = agora
                    
                    # Processar ação da tecla
                    if tecla['texto'] == "SPACE":
                        self.texto += " "
                    elif tecla['texto'] == "BACK":
                        self.texto = self.texto[:-1]
                    elif tecla['texto'] == "CLEAR":
                        self.texto = ""
                    elif tecla['texto'] == "ENTER":
                        self.texto += "\n"
                    else:
                        self.texto += tecla['texto']
                    
                    # Limitar tamanho do texto
                    if len(self.texto) > 500:
                        self.texto = self.texto[-500:]
                    
                    break
    
    def desenhar_interface(self, frame):
        """Desenha a interface semi-transparente"""
        h, w = frame.shape[:2]
        
        # Overlay semi-transparente
        overlay = frame.copy()
        cv2.rectangle(overlay, (20, 20), (w - 20, h - 20), self.COR_FUNDO, -1)
        cv2.addWeighted(overlay, 0.2, frame, 0.8, 0, frame)
        
        # Bordas
        cv2.rectangle(frame, (20, 20), (w - 20, h - 20), self.COR_EDITOR_BORDA, 2)
        
        # FPS
        cv2.putText(frame, f"FPS: {int(self.fps)}", (w - 120, 50),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        # Instruções
        cv2.putText(frame, "ESC: Sair | Mova o dedo para cima e para baixo para clicar", 
                   (30, h - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    def executar(self):
        """Loop principal do programa"""
        print("Vision Keyboard iniciado. Pressione ESC para sair.")
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                print("Erro: Não foi possível capturar o frame")
                break
            
            # Espelhar a imagem
            frame = cv2.flip(frame, 1)
            
            # Processar FPS
            agora = time.time()
            self.fps = 1 / (agora - self.tempo_anterior)
            self.tempo_anterior = agora
            
            # Processar detecção de mãos
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            resultado = self.hands.process(rgb)
            
            # Desenhar interface
            self.desenhar_interface(frame)
            self.desenhar_editor(frame)
            self.desenhar_teclado(frame)
            
            # Processar landmarks das mãos
            if resultado.multi_hand_landmarks:
                for hand_landmarks in resultado.multi_hand_landmarks:
                    # Desenhar conexões da mão
                    self.mp_draw.draw_landmarks(
                        frame, 
                        hand_landmarks, 
                        self.mp_hands.HAND_CONNECTIONS,
                        self.mp_styles.get_default_hand_landmarks_style(),
                        self.mp_styles.get_default_hand_connections_style()
                    )
                    
                    h, w = frame.shape[:2]
                    dedos = [4, 8, 12, 16, 20]  # Pontas dos dedos
                    
                    for d in dedos:
                        ponto = hand_landmarks.landmark[d]
                        x = int(ponto.x * w)
                        y = int(ponto.y * h)
                        
                        # Desenhar círculo nos dedos
                        cv2.circle(frame, (x, y), 8, self.COR_DEDO, -1)
                        cv2.circle(frame, (x, y), 8, (0, 0, 0), 2)
                        
                        # Verificar movimento vertical
                        if d in self.pos_anterior:
                            dy = y - self.pos_anterior[d]
                            self.processar_clique(d, x, y, dy)
                        
                        self.pos_anterior[d] = y
            
            # Mostrar frame
            cv2.imshow("Vision Keyboard", frame)
            
            # Sair com ESC
            if cv2.waitKey(1) == 27:
                break
        
        self.finalizar()
    
    def finalizar(self):
        """Limpa os recursos ao finalizar"""
        self.cap.release()
        cv2.destroyAllWindows()
        print("Vision Keyboard finalizado.")

# Executar o programa
if __name__ == "__main__":
    try:
        teclado = VisionKeyboard()
        teclado.executar()
    except Exception as e:
        print(f"Erro: {e}")
        cv2.destroyAllWindows()
