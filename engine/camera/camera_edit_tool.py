import arcade
import math
import PIL.Image, PIL.ImageDraw

PIXELS_PER_METER = 32.0 
GRID_LOGIC_SIZE = 0.25

class CameraEditTool:
    def __init__(self):
        self.cursor_texture = self._make_cursor_texture()
        self.cursor_sprite = arcade.Sprite(self.cursor_texture)
        self.cursor_sprite.visible = False 
        
        # Arcade 3.0 SpriteList
        self.cursor_list = arcade.SpriteList()
        self.cursor_list.append(self.cursor_sprite)
        
        self.selected_lx = 0
        self.selected_ly = 0

    def update_position(self, mouse_x, mouse_y, camera_settings, iso_view_class):
        unprojected = camera_settings.unproject((mouse_x, mouse_y))
        wx, wy = unprojected[0], unprojected[1]
        
        lx, ly = iso_view_class.screen_pos_to_logic_pos(wx, wy)
        
        # [Core Fix] Use floor to match grid logic exactly
        gx = math.floor(lx / GRID_LOGIC_SIZE)
        gy = math.floor(ly / GRID_LOGIC_SIZE)
        
        center_lx = gx * GRID_LOGIC_SIZE + (GRID_LOGIC_SIZE / 2)
        center_ly = gy * GRID_LOGIC_SIZE + (GRID_LOGIC_SIZE / 2)
        
        self.selected_lx = center_lx
        self.selected_ly = center_ly
        
        sx, sy = iso_view_class.to_screen(center_lx, center_ly)
        
        self.cursor_sprite.center_x = sx
        self.cursor_sprite.center_y = sy
        self.cursor_sprite.visible = True

    def draw(self):
        if self.cursor_sprite.visible:
            self.cursor_list.draw()

    def _make_cursor_texture(self):
        w_px = int(GRID_LOGIC_SIZE * PIXELS_PER_METER * 2) 
        h_px = w_px // 2 
        
        img = PIL.Image.new('RGBA', (w_px, h_px), (0, 0, 0, 0))
        draw = PIL.ImageDraw.Draw(img)
        
        fill_color = (255, 165, 0, 100) 
        outline_color = (255, 200, 0, 200)
        
        mid_x = w_px // 2
        mid_y = h_px // 2
        
        points = [
            (mid_x, 0),
            (w_px - 1, mid_y),
            (mid_x, h_px - 1),
            (0, mid_y)
        ]
        
        draw.polygon(points, fill=fill_color, outline=outline_color)
        return arcade.Texture(image=img)
