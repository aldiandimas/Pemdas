import pygame
import sys
import math # Walaupun pygame.pi sudah ada, ini baik untuk kejelasan

# --- KONFIGURASI & WARNA ---
pygame.init()

LEBAR_LAYAR = 800
TINGGI_LAYAR = 600
screen = pygame.display.set_mode((LEBAR_LAYAR, TINGGI_LAYAR))
pygame.display.set_caption("Game Kereta: Level & Rintangan")

# Palette Warna
PUTIH = (255, 255, 255)
HITAM = (0, 0, 0)
TANAH = (210, 180, 140)
TANAH_GELAP = (139, 69, 19)
REL_WARNA = (80, 80, 80) # Variabel warna rel yang benar
HIJAU_KERETA = (34, 139, 34)
MERAH = (220, 20, 60)
ABU_BATU = (105, 105, 105)
RUMPUT_MUDA = (150, 200, 150)
RUMPUT_TUA = (50, 100, 50)

# Grid Config
UKURAN_SEL = 80
OFFSET_X = 120
OFFSET_Y = 100
KOLOM = 7
BARIS = 4

# Tipe Grid
KOSONG = 0
LURUS_HOR = 1
LURUS_VER = 2
BELOK_KN_BW = 3 # Kanan-Bawah / Kiri-Atas (Sudut Kiri Bawah)
BELOK_BW_KN = 4 # Bawah-Kanan / Atas-Kiri (Sudut Kanan Bawah)
RINTANGAN = 9   # Batu/Tembok (Tidak bisa dibangun)

# --- DATA LEVEL BARU (DENGAN PENINGKATAN KESULITAN) ---
# Format: 'obs': [(x,y)...], 'start': (x,y), 'finish': (x,y), 'deskripsi': "..."
LEVEL_MAPS = [
    { # LEVEL 1: Dasar Lurus (Tutorial)
        "deskripsi": "Hubungkan START ke FINISH dengan rel lurus.",
        "obs": [(2, 2), (3, 2), (4, 2)], 
        "start": (0, 1), 
        "finish": (6, 1)
    },
    { # LEVEL 2: Belokan Wajib Sederhana
        "deskripsi": "Gunakan rel belok pertama Anda untuk menghindari batu di jalur utama.",
        "obs": [(3, 1), (5, 0), (5, 2)], 
        "start": (0, 0), 
        "finish": (6, 0)
    },
    { # LEVEL 3: Zig Zag (Memutar ke Bawah)
        "deskripsi": "Susun jalur yang berliku-liku menuju stasiun bawah.",
        "obs": [(2, 0), (2, 1), (4, 2), (4, 3)], 
        "start": (0, 0), 
        "finish": (6, 3)
    },
    { # LEVEL 4: Siku Ganda & Rintangan Penuh
        "deskripsi": "Gunakan belokan siku ganda. Hati-hati dengan posisi batu yang membatasi.",
        "obs": [(1, 0), (1, 2), (3, 1), (5, 0), (5, 2)], 
        "start": (0, 1), 
        "finish": (6, 1)
    },
    { # LEVEL 5: Maze Vertikal & Horizontal (Paling Sulit)
        "deskripsi": "Ini adalah jalur panjang dan kompleks. Rencanakan belokan Anda dari awal!",
        "obs": [(1, 1), (3, 0), (3, 2), (4, 1), (5, 3)], 
        "start": (0, 3), 
        "finish": (6, 0)
    }
]

# --- KELAS UTAMA ---

class GameState:
    def __init__(self):
        self.current_level_idx = 0
        self.selected_piece = LURUS_HOR
        
        # siapkan status awal
        self.train_running = False
        self.game_over = False
        self.win = False

        # load level pertama
        self.load_level(self.current_level_idx)


    def load_level(self, level_idx):
        """Memuat konfigurasi level berdasarkan index"""
        if level_idx >= len(LEVEL_MAPS):
            print("Semua Level Selesai! Kembali ke Level 1.")
            self.current_level_idx = 0 # Loop balik ke level 1
            level_idx = 0

        data = LEVEL_MAPS[level_idx]
        
        # 1. Reset Grid
        self.grid = [[KOSONG for _ in range(KOLOM)] for _ in range(BARIS)]
        
        # 2. Pasang Rintangan
        for (bx, by) in data['obs']:
            self.grid[by][bx] = RINTANGAN
            
        # 3. Set Start & Finish
        self.start_pos = data['start'] # (grid_x, grid_y)
        self.finish_pos = data['finish']
        
        # 4. Reset Status Kereta
        self.reset_train()
        
        print(f"Level {level_idx + 1} Dimuat!")

    def reset_train(self):
        self.train_running = False
        self.game_over = False
        self.win = False
        
        # Posisi pixel awal (di sebelah kiri kotak Start)
        sx, sy = self.start_pos
        self.train_dir = [1, 0] # Default gerak ke kanan
        
        # Set posisi pixel tepat sebelum masuk grid start
        start_pixel_x = OFFSET_X + (sx * UKURAN_SEL) - UKURAN_SEL
        start_pixel_y = OFFSET_Y + (sy * UKURAN_SEL) + (UKURAN_SEL // 2)
        
        self.train_pixel_pos = [start_pixel_x, start_pixel_y]

state = GameState()

# --- FUNGSI GAMBAR ---

def draw_track_piece(surface, x, y, type):
    cx = x + UKURAN_SEL // 2
    cy = y + UKURAN_SEL // 2
    
    if type == RINTANGAN:
        # Gambar Batu yang lebih estetik
        pygame.draw.rect(surface, ABU_BATU, (x+10, y+10, UKURAN_SEL-20, UKURAN_SEL-20), border_radius=10)
        pygame.draw.circle(surface, (80,80,80), (x+25, y+30), 8)
        pygame.draw.circle(surface, (80,80,80), (x+55, y+50), 10)
        return

    # Gambar Rel (Sederhana)
    tebal = 6
    if type == LURUS_HOR:
        # Bantalan rel
        for i in range(10, UKURAN_SEL, 20):
            pygame.draw.line(surface, TANAH_GELAP, (x+i, cy-10), (x+i, cy+10), 4)
        # Rel Besi
        pygame.draw.line(surface, REL_WARNA, (x, cy - tebal//2), (x+UKURAN_SEL, cy - tebal//2), 2)
        pygame.draw.line(surface, REL_WARNA, (x, cy + tebal//2), (x+UKURAN_SEL, cy + tebal//2), 2)


    elif type == LURUS_VER:
        # Bantalan rel
        for i in range(10, UKURAN_SEL, 20):
            pygame.draw.line(surface, TANAH_GELAP, (cx-10, y+i), (cx+10, y+i), 4)
        # Rel Besi
        pygame.draw.line(surface, REL_WARNA, (cx - tebal//2, y), (cx - tebal//2, y+UKURAN_SEL), 2)
        pygame.draw.line(surface, REL_WARNA, (cx + tebal//2, y), (cx + tebal//2, y+UKURAN_SEL), 2)
            
    elif type == BELOK_KN_BW: # Kanan-Bawah / Kiri-Atas (Sudut Kiri Bawah)
        # Gambar belokan menggunakan arc
        arc_rect = (x - UKURAN_SEL // 2, y + UKURAN_SEL // 2, UKURAN_SEL, UKURAN_SEL)
        pygame.draw.arc(surface, REL_WARNA, arc_rect, 0, math.pi / 2, 2)
        
    elif type == BELOK_BW_KN: # Bawah-Kanan / Atas-Kiri (Sudut Kanan Bawah)
        # Gambar belokan menggunakan arc
        arc_rect = (x + UKURAN_SEL // 2, y + UKURAN_SEL // 2, UKURAN_SEL, UKURAN_SEL)
        pygame.draw.arc(surface, REL_WARNA, arc_rect, math.pi / 2, math.pi, 2)


def draw_train(surface, pos, direction):
    # Gambar Kereta yang lebih detail
    
    lebar_body = 30
    tinggi_body = 20
    
    body_color = HIJAU_KERETA
    window_color = (173, 216, 230)
    
    if direction[0] != 0: # Horizontal (Gerak Kiri/Kanan)
        body_rect = (pos[0] - lebar_body//2, pos[1] - tinggi_body//2, lebar_body, tinggi_body)
        # Jendela
        pygame.draw.rect(surface, window_color, (pos[0]-10, pos[1]-5, 8, 10))
        pygame.draw.rect(surface, window_color, (pos[0]+2, pos[1]-5, 8, 10))
    else: # Vertical (Gerak Atas/Bawah)
        body_rect = (pos[0] - tinggi_body//2, pos[1] - lebar_body//2, tinggi_body, lebar_body)
        # Jendela
        pygame.draw.rect(surface, window_color, (pos[0]-5, pos[1]-10, 10, 8))
        pygame.draw.rect(surface, window_color, (pos[0]-5, pos[1]+2, 10, 8))

    # Body Kereta Utama
    pygame.draw.rect(surface, body_color, body_rect, border_radius=5)
    # Roda (hanya visual kecil)
    pygame.draw.circle(surface, HITAM, (pos[0], pos[1] + 10), 3)


def draw_grid():
    for r in range(BARIS):
        for c in range(KOLOM):
            rect_x = OFFSET_X + c * UKURAN_SEL
            rect_y = OFFSET_Y + r * UKURAN_SEL
            
            # Warna tanah (lebih jelas)
            color = TANAH
            if (c, r) == state.start_pos: color = (200, 255, 200) # Hijau muda utk Start
            if (c, r) == state.finish_pos: color = (255, 255, 200) # Kuning muda utk Finish
            
            pygame.draw.rect(screen, color, (rect_x, rect_y, UKURAN_SEL, UKURAN_SEL))
            pygame.draw.rect(screen, (180, 150, 100), (rect_x, rect_y, UKURAN_SEL, UKURAN_SEL), 2)

            # Gambar isi grid (Rel / Batu)
            piece = state.grid[r][c]
            draw_track_piece(screen, rect_x, rect_y, piece)
            
            # Label Start/Finish
            font = pygame.font.Font(None, 20)
            if (c, r) == state.start_pos:
                screen.blit(font.render("START", True, HITAM), (rect_x+5, rect_y+5))
            if (c, r) == state.finish_pos:
                screen.blit(font.render("FINISH", True, HITAM), (rect_x+5, rect_y+5))

def draw_ui():
    # Tombol Inventory
    inv_y = TINGGI_LAYAR - 100
    labels = ["Hapus", "Hor", "Ver", "Siku 1", "Siku 2"]
    types = [KOSONG, LURUS_HOR, LURUS_VER, BELOK_KN_BW, BELOK_BW_KN]
    
    for i, t in enumerate(types):
        bx = 50 + i * 90
        
        # Kotak Pilihan
        col = (255, 255, 255) if state.selected_piece != t else (100, 255, 100)
        pygame.draw.rect(screen, col, (bx, inv_y, 80, 60))
        pygame.draw.rect(screen, HITAM, (bx, inv_y, 80, 60), 2)
        
        # Pratinjau Rel (Disesuaikan untuk skala menu)
        cx = bx + 40
        cy = inv_y + 35
        tebal = 4
        
        if t == LURUS_HOR:
            pygame.draw.line(screen, REL_WARNA, (bx + 10, cy), (bx + 70, cy), tebal)
        elif t == LURUS_VER:
            pygame.draw.line(screen, REL_WARNA, (cx, inv_y + 10), (cx, inv_y + 50), tebal)
        elif t == BELOK_KN_BW:
            pygame.draw.arc(screen, REL_WARNA, (cx - 30, cy - 30, 40, 40), 0, math.pi / 2, tebal)
        elif t == BELOK_BW_KN:
            # PERBAIKAN: Mengganti REL_WARMA menjadi REL_WARNA
            pygame.draw.arc(screen, REL_WARNA, (cx - 10, cy - 30, 40, 40), math.pi / 2, math.pi, tebal) 
        elif t == RINTANGAN:
            pygame.draw.rect(screen, ABU_BATU, (bx+20, inv_y+20, 40, 20), border_radius=5)

        # Label Teks
        font = pygame.font.Font(None, 20)
        screen.blit(font.render(labels[i], True, HITAM), (bx+10, inv_y+5))
    
    # Info Level
    font_lvl = pygame.font.Font(None, 40)
    screen.blit(font_lvl.render(f"LEVEL: {state.current_level_idx + 1}", True, HITAM), (50, 30))
    
    # TAMPILAN DESKRIPSI LEVEL BARU
    font_desc = pygame.font.Font(None, 24)
    # Ambil deskripsi level saat ini
    desc_text = LEVEL_MAPS[state.current_level_idx]["deskripsi"]
    screen.blit(font_desc.render(desc_text, True, HITAM), (50, 65))

    # Tombol Aksi (Jalan / Next Level)
    btn_rect = (LEBAR_LAYAR - 220, TINGGI_LAYAR - 90, 200, 60)
    if state.win:
        pygame.draw.rect(screen, (0, 0, 200), btn_rect, border_radius=10) # Biru
        txt = "LEVEL SELANJUTNYA >>"
    elif state.train_running:
        pygame.draw.rect(screen, MERAH, btn_rect, border_radius=10)
        txt = "RESET"
    else:
        pygame.draw.rect(screen, HIJAU_KERETA, btn_rect, border_radius=10)
        txt = "JALANKAN KERETA"
        
    font_btn = pygame.font.Font(None, 24)
    text_surf = font_btn.render(txt, True, PUTIH)
    screen.blit(text_surf, (LEBAR_LAYAR - 200, TINGGI_LAYAR - 70))

def update_logic():
    
    if not state.train_running or state.game_over or state.win:
        return

    speed = 5
    state.train_pixel_pos[0] += state.train_dir[0] * speed
    state.train_pixel_pos[1] += state.train_dir[1] * speed

    # Konversi pixel ke grid
    curr_gx = int((state.train_pixel_pos[0] - OFFSET_X) // UKURAN_SEL)
    curr_gy = int((state.train_pixel_pos[1] - OFFSET_Y) // UKURAN_SEL)

    # Cek Menang (Sampai di grid Finish)
    if (curr_gx, curr_gy) == state.finish_pos:
        # Cek apakah sudah agak ke tengah grid finish
        center_target_x = OFFSET_X + curr_gx * UKURAN_SEL + UKURAN_SEL//2
        dist = abs(state.train_pixel_pos[0] - center_target_x)
        if dist < speed * 2:
            state.win = True
            state.train_running = False
            print("Level Selesai!")
        return

    # Cek Keluar Batas / Masuk Grid Start lagi
    if curr_gx < 0: return # Masih fase keberangkatan
    
    if curr_gx >= KOLOM or curr_gy >= BARIS or curr_gy < 0:
        state.game_over = True
        return

    # LOGIKA UTAMA: BELOKAN & TABRAKAN
    center_tile_x = OFFSET_X + curr_gx * UKURAN_SEL + (UKURAN_SEL // 2)
    center_tile_y = OFFSET_Y + curr_gy * UKURAN_SEL + (UKURAN_SEL // 2)
    
    # PERBAIKAN: Perhitungan Jarak Euclidean (Pythagoras)
    # Rumus: dist = sqrt((dx)^2 + (dy)^2)
    dx_sq = (state.train_pixel_pos[0] - center_tile_x)**2
    dy_sq = (state.train_pixel_pos[1] - center_tile_y)**2
    dist = (dx_sq + dy_sq)**0.5 # Menggunakan **2 dan **0.5
    
    if dist < speed: # Saat kereta tepat di tengah kotak
        track = state.grid[curr_gy][curr_gx]
        
        if track == KOSONG or track == RINTANGAN:
            state.game_over = True # Tabrakan
        
        # Logika Belokan Sederhana
        # 1. Jika rel Lurus, arah tidak berubah (tapi harus sesuai arah datang)
        elif track == LURUS_HOR:
            if state.train_dir[1] != 0: state.game_over = True # Datang dari atas/bawah ke rel horizontal = Crash
        elif track == LURUS_VER:
            if state.train_dir[0] != 0: state.game_over = True

        # 2. Belokan Siku (Disederhanakan)
        elif track == BELOK_KN_BW:  
            # Bisa dipakai: Dari Kiri ke Bawah, ATAU Dari Atas ke Kiri
            if state.train_dir == [1, 0]: # Masuk dari Kiri
                state.train_dir = [0, 1] # Keluar ke Bawah
                state.train_pixel_pos = [center_tile_x, center_tile_y] # Snap
            elif state.train_dir == [0, -1]: # Masuk dari Bawah (naik)
                state.train_dir = [-1, 0] # Keluar ke Kiri
                state.train_pixel_pos = [center_tile_x, center_tile_y]
            else:
                state.game_over = True # Arah datang salah

        elif track == BELOK_BW_KN:
            # Bisa dipakai: Dari Bawah ke Kanan, ATAU Dari Kanan ke Bawah
            if state.train_dir == [0, -1]: # Masuk dari Bawah (naik)
                state.train_dir = [1, 0] # Keluar ke Kanan
                state.train_pixel_pos = [center_tile_x, center_tile_y]
            elif state.train_dir == [-1, 0]: # Masuk dari Kanan (gerak kiri)
                state.train_dir = [0, 1] # Keluar ke Bawah
                state.train_pixel_pos = [center_tile_x, center_tile_y]
            elif state.train_dir == [1, 0]: # Masuk dari Kiri
                state.game_over = True # Nabrak siku
                 
# --- LOOP UTAMA ---
clock = pygame.time.Clock()
running = True

while running:
    # --- VISUAL BARU: Latar Belakang & Border ---
    screen.fill((135, 206, 235)) # Langit biru muda
    
    # Gambar 'Tanah/Rumput' di bawah grid
    land_rect = (OFFSET_X - 20, OFFSET_Y - 20, 
                  KOLOM * UKURAN_SEL + 40, BARIS * UKURAN_SEL + 40)
    pygame.draw.rect(screen, RUMPUT_MUDA, land_rect, border_radius=15)
    pygame.draw.rect(screen, RUMPUT_TUA, land_rect, 5, border_radius=15)
    # Awan Sederhana
    pygame.draw.circle(screen, PUTIH, (150, 80), 30)
    pygame.draw.circle(screen, PUTIH, (200, 70), 40)
    pygame.draw.circle(screen, PUTIH, (250, 85), 25)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            
            # 1. Klik Grid (Taruh Rel)
            gx = (mx - OFFSET_X) // UKURAN_SEL
            gy = (my - OFFSET_Y) // UKURAN_SEL
            
            if 0 <= gx < KOLOM and 0 <= gy < BARIS:
                if not state.train_running and not state.win:
                    if state.grid[gy][gx] != RINTANGAN:
                        state.grid[gy][gx] = state.selected_piece

            # 2. Klik Inventory
            if my > TINGGI_LAYAR - 100:
                idx = (mx - 50) // 90
                types = [KOSONG, LURUS_HOR, LURUS_VER, BELOK_KN_BW, BELOK_BW_KN]
                if 0 <= idx < len(types):
                    state.selected_piece = types[idx]

            # 3. Tombol Aksi (Kanan Bawah)
            btn_area = (LEBAR_LAYAR - 220, TINGGI_LAYAR - 90, 200, 60)
            if LEBAR_LAYAR - 220 < mx < LEBAR_LAYAR - 20 and TINGGI_LAYAR - 90 < my < TINGGI_LAYAR - 30:
                if state.win:
                    # Next Level
                    state.current_level_idx += 1
                    state.load_level(state.current_level_idx)
                elif state.train_running or state.game_over:
                    state.reset_train()
                else:
                    state.train_running = True

    update_logic()
    
    draw_grid()
    draw_ui()
    
    # Draw Train (Gunakan fungsi baru)
    draw_train(screen, state.train_pixel_pos, state.train_dir)
    
    # Pesan Status dengan Efek
    if state.game_over:
        # Overlay Merah Semi-Transparan
        overlay = pygame.Surface((LEBAR_LAYAR, TINGGI_LAYAR), pygame.SRCALPHA)
        overlay.fill((255, 0, 0, 100)) # Merah dengan Alpha 100
        screen.blit(overlay, (0, 0))
        
        f = pygame.font.Font(None, 100)
        text_surf = f.render("CRASH!!", True, PUTIH)
        # Efek goyangan (Shaking effect)
        shake_offset = clock.get_rawtime() % 10 - 5
        screen.blit(text_surf, (LEBAR_LAYAR//2 - text_surf.get_width()//2 + shake_offset, TINGGI_LAYAR//2))

    elif state.win:
        # Overlay Biru Muda Semi-Transparan
        overlay = pygame.Surface((LEBAR_LAYAR, TINGGI_LAYAR), pygame.SRCALPHA)
        overlay.fill((0, 0, 200, 80)) # Biru dengan Alpha 80
        screen.blit(overlay, (0, 0))
        
        f = pygame.font.Font(None, 100)
        text_surf = f.render("HEBAT!", True, (255, 255, 0)) # Kuning cerah
        screen.blit(text_surf, (LEBAR_LAYAR//2 - text_surf.get_width()//2, TINGGI_LAYAR//2))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()