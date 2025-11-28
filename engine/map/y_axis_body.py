import arcade
import PIL.Image, PIL.ImageDraw

# 配置
PIXELS_PER_METER = 32.0 
GRID_LOGIC_SIZE = 0.25

class YAxisBody:
    """
    Y轴实体 (体素方块)
    """
    def __init__(self, gx, gy, height=0.25, color=arcade.color.GRAY):
        self.gx = gx
        self.gy = gy
        self.height_m = height  # 物理高度 (米)
        self.color = color
        
        self.lx = gx * GRID_LOGIC_SIZE + GRID_LOGIC_SIZE/2
        self.ly = gy * GRID_LOGIC_SIZE + GRID_LOGIC_SIZE/2
        
        self.sprite = self._create_sprite()

    def _create_sprite(self):
        """生成符合 ISO 透视的 Sprite"""
        # 1. 基础宽度 (逻辑网格投影宽度)
        # 0.25m网格 -> 屏幕宽度 16px
        w_px = int(GRID_LOGIC_SIZE * PIXELS_PER_METER * 2) 
        
        # 2. 柱身高度 (Z轴高度)
        # 0.25m高度 -> 8px
        body_h_px = int(self.height_m * PIXELS_PER_METER)
        
        # 3. 顶盖高度 (透视造成的菱形高度)
        # 2:1 比例下，菱形高度是宽度的一半
        cap_h_px = w_px // 2
        
        # 4. 总图片高度
        total_h_px = body_h_px + cap_h_px
        
        # 5. 根据高度微调颜色 (可选：越高越亮，方便编辑器观察堆叠)
        # 基础颜色变暗一点，叠高了变亮
        tint_factor = min(1.0, 0.5 + (self.height_m / 5.0)) 
        base_color = self._tint_color(self.color, tint_factor)

        # 6. 生成纹理
        texture = self._make_pillar_texture(w_px, total_h_px, body_h_px, base_color)
        
        # 7. 创建 Sprite
        sprite = arcade.Sprite(texture)
        return sprite

    def _tint_color(self, color, factor):
        """调整颜色亮度"""
        if not isinstance(color, tuple):
            if hasattr(color, 'r'): color = (color.r, color.g, color.b)
            else: color = (128, 128, 128)
        
        r = int(color[0] * factor)
        g = int(color[1] * factor)
        b = int(color[2] * factor)
        return (r, g, b, 255)

    def _make_pillar_texture(self, width, total_height, body_height, color):
        """绘制等轴测立方体"""
        img = PIL.Image.new('RGBA', (width, total_height), (0, 0, 0, 0))
        draw = PIL.ImageDraw.Draw(img)
        
        r, g, b = color[0], color[1], color[2]
        
        # 光照面
        col_top = (min(255, int(r*1.2)), min(255, int(g*1.2)), min(255, int(b*1.2)), 255)
        col_left = (r, g, b, 255)
        col_right = (int(r*0.7), int(g*0.7), int(b*0.7), 255)
        
        mid_x = width // 2
        cap_h = width // 2 
        
        # --- 顶点坐标 ---
        t_top = (mid_x, 0)
        t_left = (0, cap_h // 2)
        t_right = (width - 1, cap_h // 2)
        t_btm = (mid_x, cap_h)
        
        b_left = (0, cap_h // 2 + body_height)
        b_right = (width - 1, cap_h // 2 + body_height)
        b_btm = (mid_x, cap_h + body_height)
        
        # --- 绘制 ---
        # 侧面
        if body_height > 0:
            draw.polygon([t_left, t_btm, b_btm, b_left], fill=col_left)
            draw.polygon([t_right, t_btm, b_btm, b_right], fill=col_right)
        
        # 顶面
        draw.polygon([t_top, t_right, t_btm, t_left], fill=col_top)
        
        # 轮廓线 (稍微淡一点，不然太黑)
        outline_col = (0, 0, 0, 80)
        if body_height > 0:
            draw.line([t_btm, b_btm], fill=outline_col, width=1)
            draw.line([t_left, b_left], fill=outline_col, width=1)
            draw.line([t_right, b_right], fill=outline_col, width=1)
            
        draw.line([t_top, t_right, t_btm, t_left, t_top], fill=outline_col, width=1)
        
        return arcade.Texture(image=img)
