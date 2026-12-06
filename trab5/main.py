import pygame
# Foi utilizado o gemini para o design do jogo e reorganizar o código e os comentários

# --- CONFIGURAÇÕES ---
TILE = 48
COLS, ROWS = 16, 11
WIDTH = COLS * TILE
HEIGHT = ROWS * TILE + 65
FPS = 60


def gerar_sprites_grid_dupla():
    """Gera as 16 sprites (0 a 15) baseadas nos 4 cantos da Grid Dupla."""
    sprites = {}
    meio = TILE // 2
    cor_grama = (62, 150, 84)
    cor_borda = (218, 188, 122)
    cor_rocha = (98, 92, 116)

    for mask in range(16):
        surf = pygame.Surface((TILE, TILE))
        surf.fill(cor_grama)

        tl = bool(mask & 1)  # Canto superior esquerdo
        tr = bool(mask & 2)  # Canto superior direito
        bl = bool(mask & 4)  # Canto inferior esquerdo
        br = bool(mask & 8)  # Canto inferior direito

        # Desenha primeiro a camada da borda (raio + 3) e depois o recheio da rocha
        for cor, extra in ((cor_borda, 3), (cor_rocha, 0)):
            if tl and tr:
                pygame.draw.rect(surf, cor, (0, 0, TILE, meio + extra))
            if bl and br:
                pygame.draw.rect(surf, cor, (0, meio - extra, TILE, meio + extra))
            if tl and bl:
                pygame.draw.rect(surf, cor, (0, 0, meio + extra, TILE))
            if tr and br:
                pygame.draw.rect(surf, cor, (meio - extra, 0, meio + extra, TILE))

            if tl:
                pygame.draw.circle(surf, cor, (0, 0), meio + extra)
            if tr:
                pygame.draw.circle(surf, cor, (TILE, 0), meio + extra)
            if bl:
                pygame.draw.circle(surf, cor, (0, TILE), meio + extra)
            if br:
                pygame.draw.circle(surf, cor, (TILE, TILE), meio + extra)

        sprites[mask] = surf
    return sprites


def criar_mapa_inicial():
    mapa = [[0] * COLS for _ in range(ROWS)]
    # Bordas externas sólidas
    for r in range(ROWS):
        mapa[r][0] = mapa[r][COLS - 1] = 1
    for c in range(COLS):
        mapa[0][c] = mapa[ROWS - 1][c] = 1

    # Blocos internos para demonstrar cantos e bordas
    obstaculos = [
        (2, 3), (2, 4), (3, 3),
        (2, 10), (3, 10), (4, 10), (4, 11),
        (6, 5), (6, 6), (7, 5), (7, 6),
        (7, 12),
    ]
    for r, c in obstaculos:
        mapa[r][c] = 1
    return mapa


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Auto-Tiling Básico - Grid Dupla")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 22)

    sprites = gerar_sprites_grid_dupla()
    mapa = criar_mapa_inicial()
    player = pygame.Rect(TILE * 2, TILE * 5, 26, 26)
    mostrar_grid = False

    # Botões na barra inferior
    btn_grid = pygame.Rect(WIDTH - 315, HEIGHT - 48, 95, 32)
    btn_limpar = pygame.Rect(WIDTH - 210, HEIGHT - 48, 95, 32)
    btn_reset = pygame.Rect(WIDTH - 105, HEIGHT - 48, 95, 32)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_g:
                    mostrar_grid = not mostrar_grid
                elif event.key == pygame.K_l:
                    mapa = [[1 if r in (0, ROWS - 1) or c in (0, COLS - 1) else 0 for c in range(COLS)] for r in range(ROWS)]
                elif event.key == pygame.K_r:
                    mapa = criar_mapa_inicial()
                    player.topleft = (TILE * 2, TILE * 5)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if btn_grid.collidepoint(event.pos):
                    mostrar_grid = not mostrar_grid
                elif btn_limpar.collidepoint(event.pos):
                    mapa = [[1 if r in (0, ROWS - 1) or c in (0, COLS - 1) else 0 for c in range(COLS)] for r in range(ROWS)]
                elif btn_reset.collidepoint(event.pos):
                    mapa = criar_mapa_inicial()
                    player.topleft = (TILE * 2, TILE * 5)

        # Pintar blocos com o mouse (Esq = colisão, Dir = sem colisão)
        mx, my = pygame.mouse.get_pos()
        botoes = pygame.mouse.get_pressed()
        if my < ROWS * TILE and (botoes[0] or botoes[2]):
            c, r = mx // TILE, my // TILE
            if 0 < r < ROWS - 1 and 0 < c < COLS - 1:
                mapa[r][c] = 1 if botoes[0] else 0

        # Movimento do jogador + colisão simples nos tiles com valor 1
        teclas = pygame.key.get_pressed()
        dx = (teclas[pygame.K_RIGHT] or teclas[pygame.K_d]) - (teclas[pygame.K_LEFT] or teclas[pygame.K_a])
        dy = (teclas[pygame.K_DOWN] or teclas[pygame.K_s]) - (teclas[pygame.K_UP] or teclas[pygame.K_w])

        solidos = [
            pygame.Rect(c * TILE, r * TILE, TILE, TILE)
            for r in range(ROWS) for c in range(COLS) if mapa[r][c] == 1
        ]

        colidiu = False
        player.x += int(dx * 220 * dt)
        for parede in solidos:
            if player.colliderect(parede):
                colidiu = True
                if dx > 0:
                    player.right = parede.left
                elif dx < 0:
                    player.left = parede.right

        player.y += int(dy * 220 * dt)
        for parede in solidos:
            if player.colliderect(parede):
                colidiu = True
                if dy > 0:
                    player.bottom = parede.top
                elif dy < 0:
                    player.top = parede.bottom

        # --- DESENHO ---
        screen.fill((30, 34, 46))

        # 1. Desenha a Grid Dupla (deslocada em TILE // 2)
        for r in range(ROWS - 1):
            for c in range(COLS - 1):
                mask = (
                    (mapa[r][c] << 0)
                    | (mapa[r][c + 1] << 1)
                    | (mapa[r + 1][c] << 2)
                    | (mapa[r + 1][c + 1] << 3)
                )
                screen.blit(sprites[mask], (c * TILE + TILE // 2, r * TILE + TILE // 2))

        # 2. Grade opcional (mostra a diferença entre Grid Lógica e Grid Visual)
        if mostrar_grid:
            for r in range(ROWS):
                for c in range(COLS):
                    cor = (255, 80, 80) if mapa[r][c] == 1 else (120, 240, 150)
                    pygame.draw.rect(screen, cor, (c * TILE, r * TILE, TILE, TILE), 1)

        # 3. Jogador
        pygame.draw.rect(screen, (255, 110, 80) if colidiu else (80, 200, 255), player, border_radius=5)
        pygame.draw.rect(screen, (255, 255, 255), player, 2, border_radius=5)

        # 4. Barra de comandos e botões
        pygame.draw.rect(screen, (18, 20, 28), (0, ROWS * TILE, WIDTH, 65))
        t1 = font.render("Mouse Esq: Rocha (colide) | Mouse Dir: Grama (livre)", True, (130, 225, 255))
        t2 = font.render("WASD / Setas: Mover personagem", True, (210, 215, 225))
        screen.blit(t1, (12, ROWS * TILE + 12))
        screen.blit(t2, (12, ROWS * TILE + 36))

        for rect, texto, ativo in (
            (btn_grid, "Grid [G]", mostrar_grid),
            (btn_limpar, "Limpar [L]", False),
            (btn_reset, "Reset [R]", False),
        ):
            pygame.draw.rect(screen, (50, 155, 105) if ativo else (60, 80, 120), rect, border_radius=5)
            pygame.draw.rect(screen, (230, 235, 245), rect, 1, border_radius=5)
            lbl = font.render(texto, True, (255, 255, 255))
            screen.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
