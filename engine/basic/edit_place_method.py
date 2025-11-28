import arcade
import math

class EditPlaceTool:
    """
    编辑器批量放置工具 (修复预览与旋转)
    """
    def __init__(self, game_instance):
        self.game = game_instance
        
        # 状态数据
        self.is_dragging = False
        self.start_lx = None
        self.start_ly = None
        self.current_lx = None
        self.current_ly = None
        self.mode = None # 'LINE' or 'RECT'
        self.is_remove = False

    def start_drag(self, lx, ly, mode, is_remove=False):
        """开始拖拽"""
        self.is_dragging = True
        self.start_lx = lx
        self.start_ly = ly
        self.current_lx = lx
        self.current_ly = ly
        self.mode = mode 
        self.is_remove = is_remove

    def update_drag(self, lx, ly):
        """更新拖拽终点"""
        if not self.is_dragging: return
        self.current_lx = lx
        self.current_ly = ly

    def end_drag(self, is_confirm=True):
        """结束拖拽"""
        if not self.is_dragging: return []
        
        result_points = []
        if is_confirm:
            result_points = self._calculate_points()
            
        # 重置状态
        self.is_dragging = False
        self.start_lx = None
        self.start_ly = None
        self.mode = None
        
        return result_points

    def draw_preview(self):
        """绘制预览虚影"""
        if not self.is_dragging: return
        
        points = self._calculate_points()
        if not points: return
        
        # [修复] 创建临时 SpriteList 用于绘制
        preview_list = arcade.SpriteList()
        
        # 复用 edit_tool 的游标纹理
        texture = self.game.edit_tool.cursor_texture
        
        # 颜色: 删除=红, 建造=原色(橙)
        color = (255, 50, 50) if self.is_remove else (255, 255, 255)
        
        for (lx, ly) in points:
            s = arcade.Sprite(texture)
            s.alpha = 150
            s.color = color
            
            # [修复] 使用 iso_view.trans 进行带旋转的坐标转换
            # 这样预览块才会出现在正确的位置
            sx, sy = self.game.iso_view.trans.to_screen_transformed(lx, ly)
            s.position = (sx, sy)
            
            preview_list.append(s)
            
        # 批量绘制
        preview_list.draw()

    def _calculate_points(self):
        """计算覆盖的网格"""
        points = set() 
        grid = 0.25
        
        if self.start_lx is None or self.current_lx is None:
            return []

        gx1 = round(self.start_lx / grid)
        gy1 = round(self.start_ly / grid)
        gx2 = round(self.current_lx / grid)
        gy2 = round(self.current_ly / grid)
        
        if self.mode == 'RECT':
            min_gx, max_gx = min(gx1, gx2), max(gx1, gx2)
            min_gy, max_gy = min(gy1, gy2), max(gy1, gy2)
            
            for gx in range(min_gx, max_gx + 1):
                for gy in range(min_gy, max_gy + 1):
                    lx = gx * grid + grid/2
                    ly = gy * grid + grid/2
                    points.add((lx, ly))
                    
        elif self.mode == 'LINE':
            dx = gx2 - gx1
            dy = gy2 - gy1
            distance = max(abs(dx), abs(dy))
            
            if distance == 0:
                lx = gx1 * grid + grid/2
                ly = gy1 * grid + grid/2
                points.add((lx, ly))
            else:
                for i in range(distance + 1):
                    t = i / distance
                    gx = round(gx1 + dx * t)
                    gy = round(gy1 + dy * t)
                    
                    lx = gx * grid + grid/2
                    ly = gy * grid + grid/2
                    points.add((lx, ly))
                    
        return list(points)
