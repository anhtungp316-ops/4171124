import arcade
import arcade.shape_list
import math
import PIL.Image, PIL.ImageDraw 

# --- 模块导入 ---
try:
    from camera.camera_settings import CameraSettings
    from camera.camera_trans import CameraTransform
    from camera.iso_assets import IsoAssets
    from camera.iso_utils import to_screen, GRID_LOGIC_SIZE, PIXELS_PER_METER
    from map.y_axis_body import YAxisBody
except ImportError:
    # 路径补丁
    try:
        import sys, os
        sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
        from camera.camera_settings import CameraSettings
        from camera.camera_trans import CameraTransform
        from camera.iso_assets import IsoAssets
        from camera.iso_utils import to_screen, GRID_LOGIC_SIZE, PIXELS_PER_METER
        from map.y_axis_body import YAxisBody
    except Exception as e:
        print(f"IsometricView 导入失败: {e}")
        pass

class IsometricView:
    def __init__(self, window_width, window_height):
        self.width = window_width
        self.height = window_height
        
        # --- 子模块 ---
        self.camera = CameraSettings()       
        self.trans = CameraTransform()       
        self.assets = IsoAssets()            
        
        # --- Sprite 管理 ---
        self.all_sprites = arcade.SpriteList() 
        self.zombie_map = {}                   
        self.wall_map = {}                     
        self.item_map = {} # [新增] 掉落物 Sprite 索引
        self.player_sprite = None

    def setup_player(self):
        self.player_sprite = arcade.SpriteCircle(int(0.3 * PIXELS_PER_METER), arcade.color.AZURE)
        self.all_sprites.append(self.player_sprite)

    def sync(self, state_snapshot, delta_time):
        player_local = state_snapshot['player_local']
        entities = state_snapshot['entities']
        # [新增] 获取掉落物数据
        dropped_items = state_snapshot.get('dropped_items', {})

        # 1. 更新玩家
        sx, sy = self.trans.to_screen_transformed(player_local[0], player_local[1])
        self.player_sprite.center_x = sx
        self.player_sprite.center_y = sy
        
        # 2. 更新僵尸
        self._sync_zombies(entities)
        
        # 3. [新增] 更新掉落物
        self._sync_items(dropped_items)
        
        # 4. 摄像机跟随
        self.camera.update_smooth(sx, sy)
        
        # 5. 深度排序
        self.all_sprites.sort(key=lambda s: s.center_y - (s.height * 0.5), reverse=True)

    def sync_walls(self, obstacles_dict, y_axis_sys, force=False):
        if not force and len(obstacles_dict) == len(self.wall_map):
            return

        for s in self.wall_map.values():
            s.remove_from_sprite_lists()
        self.wall_map.clear()
        
        w_px = int(GRID_LOGIC_SIZE * PIXELS_PER_METER * 2)
        cap_h_half = (w_px // 2) / 2 

        for (gx, gy), type_id in obstacles_dict.items():
            lx = gx * GRID_LOGIC_SIZE + GRID_LOGIC_SIZE/2
            ly = gy * GRID_LOGIC_SIZE + GRID_LOGIC_SIZE/2
            
            real_height = y_axis_sys.get_height(lx, ly)
            if real_height <= 0: real_height = 0.25 

            body = YAxisBody(gx, gy, height=real_height) 
            sx, sy = self.trans.to_screen_transformed(body.lx, body.ly)
            
            body.sprite.center_x = sx
            body.sprite.center_y = sy + (body.sprite.height / 2) - cap_h_half
            
            self.all_sprites.append(body.sprite)
            self.wall_map[(gx, gy)] = body.sprite

    def draw_world(self):
        self.camera.use_world()
        
        if self.assets.grid_lines:
            cx, cy = self.camera.position
            step_x = 64 
            step_y = 32 
            snap_x = round(cx / step_x) * step_x
            snap_y = round(cy / step_y) * step_y
            self.assets.grid_lines.center_x = snap_x
            self.assets.grid_lines.center_y = snap_y
            self.assets.grid_lines.draw()
            
        self.all_sprites.draw()

    def draw_ui(self, ui_manager):
        self.camera.use_ui()
        ui_manager.draw()
        self.trans.draw_axis_indicator()

    # --- 内部辅助 ---

    def _sync_zombies(self, entities):
        active_uids = set(entities.keys())
        existing_uids = set(self.zombie_map.keys())
        
        for uid in existing_uids - active_uids:
            sprite = self.zombie_map[uid]
            sprite.remove_from_sprite_lists() 
            del self.zombie_map[uid]
            
        for uid, ent in entities.items():
            sx, sy = self.trans.to_screen_transformed(ent.x, ent.y)
            is_chasing = (hasattr(ent, 'logic') and ent.logic.state == 1)
            
            if uid in self.zombie_map:
                s = self.zombie_map[uid]
                s.position = (sx, sy)
                target_tex = self.assets.tex_chase if is_chasing else self.assets.tex_idle
                if s.texture != target_tex:
                    s.texture = target_tex
            else:
                s = arcade.Sprite(self.assets.tex_idle)
                s.position = (sx, sy)
                self.all_sprites.append(s) 
                self.zombie_map[uid] = s

    # [新增] 同步掉落物
    def _sync_items(self, items):
        active_uids = set(items.keys())
        existing_uids = set(self.item_map.keys())
        
        # 删除
        for uid in existing_uids - active_uids:
            sprite = self.item_map[uid]
            sprite.remove_from_sprite_lists()
            del self.item_map[uid]
            
        # 新增/更新
        for uid, item in items.items():
            sx, sy = self.trans.to_screen_transformed(item.x, item.y)
            
            if uid in self.item_map:
                s = self.item_map[uid]
                s.position = (sx, sy)
            else:
                # 暂时用深红色小方块代表残肢
                s = arcade.SpriteSolidColor(10, 10, arcade.color.DARK_RED)
                s.position = (sx, sy)
                self.all_sprites.append(s)
                self.item_map[uid] = s

    def _update_camera_smooth(self, target_x, target_y):
        self.camera.update_smooth(target_x, target_y)
