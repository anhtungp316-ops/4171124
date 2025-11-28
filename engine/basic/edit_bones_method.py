import arcade
from player.player_sports_method import PlayerSportsMethod
from player.sports.man_bones_draw import ManBonesRenderer

PIXELS_PER_METER = 32.0

class EditBonesMethod:
    """
    骨骼编辑器控制器 (主视角)
    """
    def __init__(self, game_instance):
        self.game = game_instance
        
        # 共享同一个 TraumaSystem
        self.body = PlayerSportsMethod(
            micro_map_system=self.game.map_mgr.middle.micro,
            trauma_system=self.game.player_trauma
        )
        
        self.renderer = ManBonesRenderer()
        self.last_projected = []

    def on_update(self, delta_time, player_lx, player_ly, logic_vx, logic_vy):
        self.body.update(delta_time, logic_vx, logic_vy, player_lx, player_ly)

    def draw(self):
        # 1. 获取玩家位置
        sx = self.game.iso_view.player_sprite.center_x
        sy = self.game.iso_view.player_sprite.center_y
        
        # 2. 计算投影
        self.last_projected = self.body.skeleton.get_projected_bones(sx, sy, scale=PIXELS_PER_METER)
        
        # 3. 绘制 (只读，用于展示)
        self.renderer.draw(self.last_projected, scale=PIXELS_PER_METER)

    def on_mouse_press(self, screen_x, screen_y, button):
        # [修改] 主视角的骨骼不再响应点击
        # 所有的编辑和测试操作都移到了右侧面板
        return False 

    def on_key_press(self, key):
        pass
