import math

# --- 全局配置 ---
PIXELS_PER_METER = 32.0 
GRID_LOGIC_SIZE = 0.25

# --- 数学工具函数 ---

def to_screen(lx, ly):
    """逻辑(米) -> 屏幕(像素)"""
    screen_x = (lx - ly) * PIXELS_PER_METER
    screen_y = (lx + ly) * PIXELS_PER_METER * 0.5
    return screen_x, screen_y

def screen_vec_to_logic_vec(sx, sy):
    """屏幕向量 -> 逻辑向量 (用于WASD)"""
    A = sx 
    B = sy * 2.0 
    dlx = (A + B) / 2
    dly = (B - A) / 2
    return dlx, dly

def screen_pos_to_logic_pos(wx, wy):
    """屏幕坐标 -> 逻辑坐标 (用于鼠标点击)"""
    A = wx / PIXELS_PER_METER
    B = wy / (PIXELS_PER_METER * 0.5)
    lx = (A + B) / 2
    ly = (B - A) / 2
    return lx, ly
