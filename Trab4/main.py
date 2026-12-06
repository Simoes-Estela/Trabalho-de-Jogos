import math
import pygame
from abc import ABC, abstractmethod
# Foi utilizado o gemini para o designe do jogo e reorganizar o código e os comentários
# --- CONFIGURAÇÕES GERAIS ---
WIDTH, HEIGHT = 800, 600
FPS = 60
GRAVIDADE = 500.0


# --- PADRÃO SINGLETON + EVENTOS (Aula 6) ---
def singleton(cls):
    instances = {}
    def get_instance(*args, **kwargs):
        if cls not in instances:
            instances[cls] = cls(*args, **kwargs)
        return instances[cls]
    return get_instance


@singleton
class EventHandler:
    def __init__(self):
        self.observers = {}

    def subscribe(self, event_type, callback):
        if event_type not in self.observers:
            self.observers[event_type] = []
        self.observers[event_type].append(callback)

    def notify(self, event_type, data=None):
        if event_type in self.observers:
            for callback in self.observers[event_type]:
                callback(data)


# --- FUNÇÕES GEOMÉTRICAS PARA COLISÃO DE POLÍGONOS ---
def ponto_mais_proximo_segmento(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    comp_sq = abx * abx + aby * aby
    if comp_sq == 0:
        return ax, ay
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / comp_sq))
    return ax + t * abx, ay + t * aby


def ponto_no_poligono(px, py, vertices):
    dentro = False
    n = len(vertices)
    j = n - 1
    for i in range(n):
        xi, yi = vertices[i]
        xj, yj = vertices[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi):
            dentro = not dentro
        j = i
    return dentro


# --- COMPONENTE DE BOTÃO NA TELA ---
class Botao:
    def __init__(self, x, y, largura, altura, texto, cor_normal, cor_hover):
        self.rect = pygame.Rect(x, y, largura, altura)
        self.texto = texto
        self.cor_normal = cor_normal
        self.cor_hover = cor_hover

    def foi_clicado(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )

    def draw(self, screen, font):
        mouse_pos = pygame.mouse.get_pos()
        cor = self.cor_hover if self.rect.collidepoint(mouse_pos) else self.cor_normal
        pygame.draw.rect(screen, cor, self.rect, border_radius=6)
        pygame.draw.rect(screen, (255, 255, 255), self.rect, 2, border_radius=6)
        txt_surf = font.render(self.texto, True, (255, 255, 255))
        screen.blit(
            txt_surf,
            (
                self.rect.centerx - txt_surf.get_width() // 2,
                self.rect.centery - txt_surf.get_height() // 2,
            ),
        )


# --- OBJETOS DO JOGO / OOP (Aula 4) ---
class GameObject(ABC):
    def __init__(self, x, y):
        self.x = x
        self.y = y

    @abstractmethod
    def update(self, dt):
        pass

    @abstractmethod
    def draw(self, screen):
        pass


class Bolinha(GameObject):
    def __init__(self, x, y, raio=11):
        super().__init__(x, y)
        self.raio = raio
        self.vx = 0.0
        self.vy = 0.0
        self.ativa = False
        self.cor = (240, 240, 255)

    def lancar(self, angulo, velocidade=620.0):
        self.vx = math.cos(angulo) * velocidade
        self.vy = math.sin(angulo) * velocidade
        self.ativa = True

    def resetar(self, x, y):
        self.x, self.y = x, y
        self.vx, self.vy = 0.0, 0.0
        self.ativa = False

    def get_bbox(self):
        return pygame.Rect(self.x - self.raio, self.y - self.raio, self.raio * 2, self.raio * 2)

    def update(self, dt):
        if not self.ativa:
            return
        self.vy += GRAVIDADE * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.x - self.raio < 0:
            self.x = self.raio
            self.vx = abs(self.vx) * 0.85
        elif self.x + self.raio > WIDTH:
            self.x = WIDTH - self.raio
            self.vx = -abs(self.vx) * 0.85

        if self.y - self.raio < 0:
            self.y = self.raio
            self.vy = abs(self.vy) * 0.85

    def draw(self, screen):
        pygame.draw.circle(screen, self.cor, (int(self.x), int(self.y)), self.raio)


class PoligonoBase(GameObject):
    def __init__(self, vertices, cor):
        xs = [v[0] for v in vertices]
        ys = [v[1] for v in vertices]
        super().__init__(min(xs), min(ys))
        self.vertices = vertices
        self.cor = cor
        self.bbox = pygame.Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

    def update(self, dt):
        pass

    def draw(self, screen):
        pygame.draw.polygon(screen, self.cor, self.vertices)
        pygame.draw.polygon(screen, (255, 255, 255), self.vertices, 2)


class PoligonoSolido(PoligonoBase):
    """Obstáculo ou alvo que impede/reflete o movimento da bolinha."""
    def __init__(self, vertices, cor, restituicao=0.82, eh_alvo=False):
        super().__init__(vertices, cor)
        self.restituicao = restituicao
        self.eh_alvo = eh_alvo
        self.atingido = False

    def ao_colidir(self):
        if self.eh_alvo and not self.atingido:
            self.atingido = True
            self.cor = (255, 215, 0)
            EventHandler().notify("ALVO_ATINGIDO", 100)


class ZonaEfeito(PoligonoBase):
    """Região poligonal que aplica efeitos SEM alterar a trajetória."""
    def __init__(self, vertices, cor, tipo_efeito):
        super().__init__(vertices, cor)
        self.tipo_efeito = tipo_efeito
        self.cooldown = 0.0

    def update(self, dt):
        if self.cooldown > 0:
            self.cooldown -= dt

    def draw(self, screen):
        surf = pygame.Surface((self.bbox.width + 4, self.bbox.height + 4), pygame.SRCALPHA)
        pts_locais = [(vx - self.bbox.x + 2, vy - self.bbox.y + 2) for vx, vy in self.vertices]
        pygame.draw.polygon(surf, (*self.cor, 110), pts_locais)
        pygame.draw.polygon(surf, (*self.cor, 255), pts_locais, 2)
        screen.blit(surf, (self.bbox.x - 2, self.bbox.y - 2))


# --- COLISOR / VISITOR (Aula 7) ---
class Collider:
    def checar_bolinha_poligono(self, bolinha, poligono):
        if not bolinha.get_bbox().colliderect(poligono.bbox):
            return None

        menor_dist_sq = float("inf")
        melhor_qx, melhor_qy = 0.0, 0.0
        n = len(poligono.vertices)

        for i in range(n):
            ax, ay = poligono.vertices[i]
            bx, by = poligono.vertices[(i + 1) % n]
            qx, qy = ponto_mais_proximo_segmento(bolinha.x, bolinha.y, ax, ay, bx, by)
            dist_sq = (bolinha.x - qx) ** 2 + (bolinha.y - qy) ** 2
            if dist_sq < menor_dist_sq:
                menor_dist_sq = dist_sq
                melhor_qx, melhor_qy = qx, qy

        dentro = ponto_no_poligono(bolinha.x, bolinha.y, poligono.vertices)
        if menor_dist_sq <= bolinha.raio ** 2 or dentro:
            dist = math.sqrt(menor_dist_sq)
            if dist > 1e-6:
                nx = (bolinha.x - melhor_qx) / dist
                ny = (bolinha.y - melhor_qy) / dist
                if dentro:
                    nx, ny = -nx, -ny
                    penetracao = bolinha.raio + dist
                else:
                    penetracao = bolinha.raio - dist
            else:
                nx, ny, penetracao = 0.0, -1.0, bolinha.raio
            return nx, ny, penetracao
        return None

    def resolver(self, bolinha, elemento, dt):
        res = self.checar_bolinha_poligono(bolinha, elemento)
        if not res:
            return

        if isinstance(elemento, PoligonoSolido):
            nx, ny, penetracao = res
            bolinha.x += nx * penetracao
            bolinha.y += ny * penetracao

            prod_escalar = bolinha.vx * nx + bolinha.vy * ny
            if prod_escalar < 0:
                bolinha.vx = (bolinha.vx - 2 * prod_escalar * nx) * elemento.restituicao
                bolinha.vy = (bolinha.vy - 2 * prod_escalar * ny) * elemento.restituicao
            elemento.ao_colidir()

        elif isinstance(elemento, ZonaEfeito):
            if elemento.tipo_efeito == "ACELERAR":
                vel_atual = math.hypot(bolinha.vx, bolinha.vy)
                if 0 < vel_atual < 950:
                    fator = 1.0 + 2.2 * dt
                    bolinha.vx *= fator
                    bolinha.vy *= fator
            elif elemento.tipo_efeito == "PONTOS" and elemento.cooldown <= 0:
                elemento.cooldown = 0.45
                EventHandler().notify("BONUS_ZONA", 50)


# --- MÁQUINA DE ESTADOS DO JOGO (Aula 5) ---
class State(ABC):
    def __init__(self, jogo):
        self.jogo = jogo

    @abstractmethod
    def handle_event(self, event):
        pass

    @abstractmethod
    def update(self, dt):
        pass

    @abstractmethod
    def draw(self, screen):
        pass


class EstadoMirando(State):
    def __init__(self, jogo):
        super().__init__(jogo)
        self.angulo = math.pi / 2  # Começa apontando reto para baixo
        self.vel_mira = 1.9
        self.btn_lancar = Botao(WIDTH // 2 - 95, 75, 190, 32, "LANÇAR [ESPAÇO]", (40, 150, 90), (60, 190, 115))

    def _disparar(self):
        self.jogo.bolinha.lancar(self.angulo)
        self.jogo.set_state(EstadoSimulando(self.jogo))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN):
            self._disparar()
        elif self.btn_lancar.foi_clicado(event):
            self._disparar()

    def update(self, dt):
        teclas = pygame.key.get_pressed()
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            self.angulo += self.vel_mira * dt
        if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            self.angulo -= self.vel_mira * dt
        self.angulo = max(0.20, min(math.pi - 0.20, self.angulo))

    def draw(self, screen):
        bx, by = self.jogo.bolinha.x, self.jogo.bolinha.y
        px = bx + math.cos(self.angulo) * 115
        py = by + math.sin(self.angulo) * 115
        pygame.draw.line(screen, (120, 220, 255), (bx, by), (px, py), 3)
        pygame.draw.circle(screen, (120, 220, 255), (int(px), int(py)), 5)
        self.btn_lancar.draw(screen, self.jogo.font_pequena)


class EstadoSimulando(State):
    def handle_event(self, event):
        pass

    def update(self, dt):
        self.jogo.bolinha.update(dt)
        for elem in self.jogo.elementos:
            elem.update(dt)
            self.jogo.collider.resolver(self.jogo.bolinha, elem, dt)

        if self.jogo.bolinha.y - self.jogo.bolinha.raio > HEIGHT - 55:
            self.jogo.vidas -= 1
            self.jogo.elementos = [
                e for e in self.jogo.elementos
                if not (isinstance(e, PoligonoSolido) and e.eh_alvo and e.atingido)
            ]
            alvos_restantes = sum(
                1 for e in self.jogo.elementos if isinstance(e, PoligonoSolido) and e.eh_alvo
            )

            if alvos_restantes == 0 or self.jogo.vidas <= 0:
                self.jogo.vitoria = (alvos_restantes == 0)
                self.jogo.set_state(EstadoFimDeJogo(self.jogo))
            else:
                self.jogo.bolinha.resetar(WIDTH // 2, 45)
                self.jogo.set_state(EstadoMirando(self.jogo))

    def draw(self, screen):
        pass


class EstadoFimDeJogo(State):
    def __init__(self, jogo):
        super().__init__(jogo)
        self.btn_jogar_novamente = Botao(
            WIDTH // 2 - 115, HEIGHT // 2 + 15, 230, 40, "JOGAR NOVAMENTE [R]", (50, 120, 210), (75, 150, 245)
        )

    def handle_event(self, event):
        if self.btn_jogar_novamente.foi_clicado(event):
            self.jogo.reiniciar()

    def update(self, dt):
        pass

    def draw(self, screen):
        overlay = pygame.Surface((WIDTH, HEIGHT - 55), pygame.SRCALPHA)
        overlay.fill((10, 12, 20, 185))
        screen.blit(overlay, (0, 0))

        msg = "VITÓRIA!" if self.jogo.vitoria else "FIM DE JOGO!"
        cor = (110, 255, 140) if self.jogo.vitoria else (255, 110, 110)
        txt = self.jogo.font_grande.render(f"{msg}  Pontos: {self.jogo.pontos}", True, cor)
        screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, HEIGHT // 2 - 45))
        self.btn_jogar_novamente.draw(screen, self.jogo.font)


# --- CLASSE PRINCIPAL / CONTEXTO ---
class JogoBolinha:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Bolinha Física - Colisão por Polígonos")
        pygame.event.pump()
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 28)
        self.font_pequena = pygame.font.Font(None, 22)
        self.font_grande = pygame.font.Font(None, 48)
        self.collider = Collider()

        self.btn_reiniciar_hud = Botao(WIDTH - 155, 10, 140, 30, "REINICIAR [R]", (160, 60, 70), (200, 80, 90))

        eh = EventHandler()
        eh.subscribe("ALVO_ATINGIDO", self.adicionar_pontos)
        eh.subscribe("BONUS_ZONA", self.adicionar_pontos)

        self.reiniciar()

    def adicionar_pontos(self, valor):
        self.pontos += valor

    def set_state(self, novo_estado):
        self.estado = novo_estado

    def reiniciar(self):
        self.pontos = 0
        self.vidas = 5
        self.vitoria = False
        self.bolinha = Bolinha(WIDTH // 2, 45)
        self.elementos = [
            PoligonoSolido([(0, 400), (140, 535), (0, 535)], (90, 110, 150)),
            PoligonoSolido([(WIDTH, 400), (WIDTH - 140, 535), (WIDTH, 535)], (90, 110, 150)),
            PoligonoSolido([(400, 340), (455, 410), (345, 410)], (110, 130, 170)),

            PoligonoSolido([(220, 165), (250, 195), (220, 225), (190, 195)], (220, 70, 90), eh_alvo=True),
            PoligonoSolido([(580, 165), (610, 195), (580, 225), (550, 195)], (220, 70, 90), eh_alvo=True),
            PoligonoSolido([(160, 300), (195, 325), (180, 365), (140, 365), (125, 325)], (220, 70, 90), eh_alvo=True),
            PoligonoSolido([(640, 300), (675, 325), (660, 365), (620, 365), (605, 325)], (220, 70, 90), eh_alvo=True),
            PoligonoSolido([(400, 450), (435, 480), (400, 510), (365, 480)], (220, 70, 90), eh_alvo=True),

            ZonaEfeito(
                [(385, 145), (415, 145), (415, 205), (435, 205), (400, 245), (365, 205), (385, 205)],
                (0, 220, 180),
                "ACELERAR",
            ),

            ZonaEfeito([(275, 265), (335, 265), (350, 310), (260, 310)], (180, 100, 255), "PONTOS"),
            ZonaEfeito([(465, 265), (525, 265), (540, 310), (450, 310)], (180, 100, 255), "PONTOS"),
        ]
        self.set_state(EstadoMirando(self))

    def desenhar_hud_e_comandos(self):
        # Placar superior
        hud = self.font.render(f"Pontos: {self.pontos}   |   Bolinhas: {self.vidas}", True, (240, 240, 240))
        self.screen.blit(hud, (15, 14))
        self.btn_reiniciar_hud.draw(self.screen, self.font_pequena)

        # Painel fixo inferior com comandos e legenda
        barra_y = HEIGHT - 55
        pygame.draw.rect(self.screen, (14, 17, 26), (0, barra_y, WIDTH, 55))
        pygame.draw.line(self.screen, (70, 85, 115), (0, barra_y), (WIDTH, barra_y), 2)

        comandos = self.font_pequena.render(
            "COMANDOS:  [Setas Esq/Dir] ou [A/D]: Mirar   |   [ESPAÇO] ou Botão: Lançar   |   [R]: Reiniciar",
            True,
            (130, 225, 255),
        )
        legenda = self.font_pequena.render(
            "ELEMENTOS:  Azul: Rampa   |   Vermelho: Alvo (+100 pts)   |   Ciano: Turbo   |   Roxo: Bônus (+50 pts)",
            True,
            (185, 195, 210),
        )
        self.screen.blit(comandos, (WIDTH // 2 - comandos.get_width() // 2, barra_y + 8))
        self.screen.blit(legenda, (WIDTH // 2 - legenda.get_width() // 2, barra_y + 31))

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif (event.type == pygame.KEYDOWN and event.key == pygame.K_r) or self.btn_reiniciar_hud.foi_clicado(event):
                    self.reiniciar()
                else:
                    self.estado.handle_event(event)

            self.estado.update(dt)

            self.screen.fill((22, 26, 38))
            for elem in self.elementos:
                elem.draw(self.screen)
            self.bolinha.draw(self.screen)
            self.estado.draw(self.screen)
            self.desenhar_hud_e_comandos()

            pygame.display.flip()

        pygame.quit()


if __name__ == "__main__":
    JogoBolinha().run()
