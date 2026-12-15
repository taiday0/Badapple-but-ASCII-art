import os
import sys
from PIL import Image
import pygame

def get_resource_path(relative_path):
    """PyInstallerで単一exe化した際の一時展開パス(sys._MEIPASS)と通常実行の両方に対応する"""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# --- 設定 ---
FPS = 30
TOTAL_FRAMES = 6572
FRAMES_DIR = get_resource_path("frames")
MUSIC_FILE = get_resource_path("music.mp3")
ICON_FILE = get_resource_path("icon.ico")

ASCII_CHARS = " .:-=+*#%@"
FONT_SIZE = 10               # 1文字のフォントサイズ（小さいほど高精細、大きいほど粗く軽い）
BG_COLOR = (0, 0, 0)         # 背景色（黒）
TEXT_COLOR = (255, 255, 255) # 文字色（白）

def render_ascii_surface(image_path, cols, rows, font, char_w, char_h, win_w, win_h):
    """画像をAAに変換し、ウィンドウ中央に配置されたSurfaceを作成する"""
    img = Image.open(image_path).convert("L")
    img = img.resize((cols, rows))
    pixels = list(img.getdata())

    surface = pygame.Surface((win_w, win_h))
    surface.fill(BG_COLOR)

    offset_x = (win_w - cols * char_w) // 2
    offset_y = (win_h - rows * char_h) // 2

    for r in range(rows):
        row_pixels = pixels[r * cols : (r + 1) * cols]
        line_str = "".join(ASCII_CHARS[p * len(ASCII_CHARS) // 256] for p in row_pixels)
        if line_str.strip():
            text_surf = font.render(line_str, True, TEXT_COLOR)
            surface.blit(text_surf, (offset_x, offset_y + r * char_h))

    return surface

def get_grid_size(orig_w, orig_h, win_w, win_h, char_w, char_h):
    """ウィンドウサイズに収まる最適なAAの(横文字数, 縦行数)を計算する"""
    max_cols = max(10, win_w // char_w)
    max_rows = max(5, win_h // char_h)

    aspect = (orig_h / orig_w) * (char_w / char_h)

    cols = max_cols
    rows = int(cols * aspect)

    if rows > max_rows:
        rows = max_rows
        cols = max(10, int(rows / aspect))

    return cols, rows

def main():
    pygame.init()
    pygame.mixer.init()

    first_frame_path = os.path.join(FRAMES_DIR, "0001.png")
    if not os.path.exists(first_frame_path) or not os.path.exists(MUSIC_FILE):
        print("エラー: music.mp3 または frames/0001.png が見つかりません。")
        return

    # ウィンドウのアイコンを設定（set_mode の前に呼ぶのが推奨）
    if os.path.exists(ICON_FILE):
        try:
            icon_surf = pygame.image.load(ICON_FILE)
            pygame.display.set_icon(icon_surf)
        except Exception:
            pass

    with Image.open(first_frame_path) as sample:
        orig_w, orig_h = sample.size

    font = pygame.font.SysFont("menlo,monaco,consolas,couriernew,monospace", FONT_SIZE)
    char_w, char_h = font.size("A")

    win_w, win_h = 800, 600
    screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    pygame.display.set_caption("Bad Apple!! AA Window Player")

    pygame.mixer.music.load(MUSIC_FILE)
    pygame.mixer.music.play()

    clock = pygame.time.Clock()
    current_frame = -1
    current_surface = None
    last_win_size = (0, 0)
    paused = False
    started = False
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.VIDEORESIZE:
                win_w, win_h = event.w, event.h
                screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    if paused:
                        pygame.mixer.music.unpause()
                        paused = False
                    else:
                        pygame.mixer.music.pause()
                        paused = True
                elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key in (pygame.K_F11, pygame.K_f):
                    pygame.display.toggle_fullscreen()
                    win_w, win_h = screen.get_size()

        # 再生開始直後はget_pos()が-1を返すことがあるので、再生が始まってから終了判定する
        if pygame.mixer.music.get_busy():
            started = True
        elif started and not paused:
            break
        pos_ms = max(0, pygame.mixer.music.get_pos())

        target_frame = int((pos_ms / 1000.0) * FPS) + 1
        if target_frame > TOTAL_FRAMES:
            break

        if target_frame != current_frame or (win_w, win_h) != last_win_size:
            frame_path = os.path.join(FRAMES_DIR, f"{target_frame:04d}.png")
            if os.path.exists(frame_path):
                cols, rows = get_grid_size(orig_w, orig_h, win_w, win_h, char_w, char_h)
                current_surface = render_ascii_surface(
                    frame_path, cols, rows, font, char_w, char_h, win_w, win_h
                )
                current_frame = target_frame
                last_win_size = (win_w, win_h)

        if current_surface:
            screen.blit(current_surface, (0, 0))
            pygame.display.flip()

        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
