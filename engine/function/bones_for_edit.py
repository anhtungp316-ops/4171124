import arcade
import arcade.gui
import math
import json
import os
from player.sports.man_bones_draw import ManBonesRenderer
from player.sports.animebasic.anime_edit_logic import ACTION_NAMES

class BonesForEditPanel:
    """
    右侧集成面板控制器 (修复版)
    """
    def __init__(self, game_instance, x_start, width):
        self.game = game_instance
        self.x_start = x_start
        self.width = width
        self.height = game_instance.height
        
        self.half_height = self.height / 2
        # Tester 区域 (右上)
        self.rect_tester = arcade.LBWH(x_start, self.half_height, width, self.half_height)
        # Anime 区域 (右下)
        self.rect_anime = arcade.LBWH(x_start, 0, width, self.half_height)
        
        self.renderer = ManBonesRenderer()
        self.manager = arcade.gui.UIManager()
        self.manager.enable()
        
        # 状态
        self.current_action = "Walk"
        self.current_frame = 0
        self.selected_bone = "chest"
        self.tester_feedback = "Ready."
        self.trauma_labels = {}
        
        self.setup_ui()

    def resize(self, width, height):
        """窗口大小改变时调整"""
        self.height = height
        self.half_height = height / 2
        self.manager.clear()
        self.setup_ui()

    def setup_ui(self):
        root = arcade.gui.UIAnchorLayout()
        self.manager.add(root)
        
        # =================================================
        # 1. Tester UI (右上)
        # =================================================
        status_box = arcade.gui.UIBoxLayout(vertical=True, space_between=4, align="right")
        
        # 标题栏 + 重置按钮
        top_row = arcade.gui.UIBoxLayout(vertical=False, space_between=10)
        top_row.add(arcade.gui.UILabel(text="[ STATUS ]", font_size=12, text_color=arcade.color.YELLOW, bold=True))
        
        # [新增] 重置创伤按钮
        reset_btn = self._create_btn("RESET ALL", width=80, height=20, color=arcade.color.DARK_GREEN)
        reset_btn.on_click = self.reset_trauma
        top_row.add(reset_btn)
        
        status_box.add(top_row)
        
        for key in self.game.player_trauma.parts.keys():
            lbl = arcade.gui.UILabel(text=f"{key}: OK", font_size=9, text_color=arcade.color.GREEN, width=120, align="right")
            self.trauma_labels[key] = lbl
            status_box.add(lbl)
            
        root.add(status_box, anchor_x="right", anchor_y="top", align_x=-10, align_y=-10)
        
        # =================================================
        # 2. Anime UI - 动作列表 (中部)
        # =================================================
        actions_box = arcade.gui.UIBoxLayout(vertical=True, space_between=5, align="left")
        actions_box.add(arcade.gui.UILabel(text="[ ANIME EDIT ]", font_size=12, bold=True))
        
        # 动作按钮 (4列布局)
        current_row = arcade.gui.UIBoxLayout(vertical=False, space_between=4)
        col_count = 0
        for act in ACTION_NAMES:
            color = arcade.color.DARK_GREEN if act == self.current_action else arcade.color.DARK_BLUE
            btn = self._create_btn(act, width=85, height=22, color=color)
            btn.on_click = self._make_act_cb(act, btn)
            current_row.add(btn)
            col_count += 1
            if col_count >= 4:
                actions_box.add(current_row)
                current_row = arcade.gui.UIBoxLayout(vertical=False, space_between=4)
                col_count = 0
        if col_count > 0: actions_box.add(current_row)
            
        root.add(actions_box, anchor_x="right", anchor_y="center", align_x=-20, align_y=-40)

        # =================================================
        # 3. Anime UI - 控制面板 (右下)
        # =================================================
        controls_box = arcade.gui.UIBoxLayout(vertical=True, space_between=8, align="left")
        
        # 帧选择
        frame_row = arcade.gui.UIBoxLayout(vertical=False, space_between=6)
        frame_row.add(arcade.gui.UILabel(text="Frame:", font_size=10, width=40))
        for i in range(6):
            b = self._create_btn(str(i), width=25, height=20)
            b.on_click = self._make_frame_cb(i)
            frame_row.add(b)
        controls_box.add(frame_row)
        
        # 旋转控制
        controls_box.add(arcade.gui.UILabel(text="Bone Rotation (Deg):", font_size=10, text_color=arcade.color.YELLOW))
        self.slider_rx = self._add_slider(controls_box, "RX")
        self.slider_ry = self._add_slider(controls_box, "RY")
        self.slider_rz = self._add_slider(controls_box, "RZ")
        
        # 保存按钮
        save_btn = self._create_btn("SAVE JSON", width=100, height=24, color=arcade.color.DARK_RED)
        save_btn.on_click = self.save_data
        controls_box.add(save_btn)
        
        # 锚定到右下角，左移 140px 以免遮挡骨骼预览
        root.add(controls_box, anchor_x="right", anchor_y="bottom", align_x=-140, align_y=10)

    def reset_trauma(self, event):
        """重置所有身体部位"""
        print("[Tester] Resetting trauma...")
        # 重新初始化创伤系统
        from player.trauma_sys import TraumaSystem
        self.game.player_trauma = TraumaSystem()
        
        # 必须重新链接引用，否则骨骼系统还在监听旧对象
        self.game.bones_ctrl.body.trauma = self.game.player_trauma
        self.game.bones_ctrl.body.hitbox.trauma_system = self.game.player_trauma
        self.game.bones_ctrl.body.break_ctrl.trauma = self.game.player_trauma
        
        self.tester_feedback = "Status Reset OK"

    def update(self):
        trauma = self.game.player_trauma
        for key, lbl in self.trauma_labels.items():
            if key not in trauma.parts: continue
            part = trauma.parts[key]
            
            if part.is_severed:
                txt, col = "SEVERED", arcade.color.DARK_RED
            elif part.current_hp < part.max_hp:
                txt, col = f"{int(part.current_hp)}", arcade.color.ORANGE
            else:
                txt, col = "OK", arcade.color.GREEN
            
            lbl.text = f"{key}: {txt}"
            if hasattr(lbl, '_label'): lbl._label.color = col
            elif hasattr(lbl, 'label'): lbl.label.color = col

    def draw(self):
        # 背景
        arcade.draw_lrbt_rectangle_filled(self.x_start, self.x_start + self.width, 0, self.height, (30, 30, 30, 255))
        arcade.draw_line(self.x_start, 0, self.x_start, self.height, arcade.color.BLACK, 2)
        arcade.draw_line(self.x_start, self.half_height, self.x_start + self.width, self.half_height, arcade.color.BLACK, 2)
        
        # Tester View
        self._draw_skeleton_view(
            center_x=self.x_start + self.width/2 - 60,
            center_y=self.half_height + self.half_height/2,
            scale=160.0,
            show_hitbox=True
        )
        
        # Anime View
        self._draw_skeleton_view(
            center_x=self.x_start + self.width - 80, 
            center_y=120,
            scale=120.0,
            show_hitbox=False
        )
        
        self.manager.draw()
        arcade.draw_text(self.tester_feedback, self.x_start + 10, self.half_height + 5, arcade.color.YELLOW, 10)

    def _draw_skeleton_view(self, center_x, center_y, scale, show_hitbox):
        skeleton = self.game.bones_ctrl.body.skeleton
        projected = skeleton.get_projected_bones(center_x, center_y, scale)
        self.renderer.show_hitbox = show_hitbox
        if not show_hitbox:
            for p in projected:
                if p['name'] == self.selected_bone:
                    arcade.draw_circle_filled(p['x1'], p['y1'], 8, arcade.color.YELLOW)
        self.renderer.draw(projected, scale=scale)

    def on_mouse_press(self, x, y, button):
        if x < self.x_start: return 
        if y > self.half_height:
            self._handle_tester_click(x, y)
        else:
            self._handle_anime_click(x, y)

    def _handle_tester_click(self, x, y):
        cx = self.x_start + self.width/2 - 60
        cy = self.half_height + self.half_height/2
        scale = 160.0
        projected = self.game.bones_ctrl.body.skeleton.get_projected_bones(cx, cy, scale)
        hitbox = self.game.bones_ctrl.body.hitbox
        hit, msg = hitbox.handle_attack(x, y, projected, scale, damage=50, damage_type="Debug")
        self.tester_feedback = msg
        if hit: print(f"[Tester] {msg}")

    def _handle_anime_click(self, x, y):
        cx = self.x_start + self.width - 80
        cy = 120
        scale = 120.0
        projected = self.game.bones_ctrl.body.skeleton.get_projected_bones(cx, cy, scale)
        
        min_dist = 20**2
        clicked = None
        for p in projected:
            dx = p['x1'] - x
            dy = p['y1'] - y
            d = dx*dx + dy*dy
            if d < min_dist:
                min_dist = d
                clicked = p['name']
        
        if clicked:
            self.selected_bone = clicked
            self.tester_feedback = f"Selected: {clicked}"
            self._update_sliders_from_bone()

    # --- 辅助 ---
    def _create_btn(self, text, width=100, height=24, color=arcade.color.DARK_BLUE):
        style = {
            "normal": {"bg_color": color, "font_size": 10, "font_color": arcade.color.WHITE},
            "hover": {"bg_color": arcade.color.BLUE, "font_size": 10, "font_color": arcade.color.WHITE},
            "press": {"bg_color": arcade.color.BLACK, "font_size": 10, "font_color": arcade.color.WHITE},
            "disabled": {"bg_color": arcade.color.GRAY, "font_size": 10, "font_color": arcade.color.DARK_GRAY}
        }
        return arcade.gui.UIFlatButton(text=text, width=width, height=height, style=style)

    def _add_slider(self, panel, label):
        row = arcade.gui.UIBoxLayout(vertical=False, space_between=5)
        lbl = arcade.gui.UILabel(text=f"{label}: 0.0", font_size=9, width=40)
        s = arcade.gui.UISlider(value=0, min_value=-3.14, max_value=3.14, width=100, height=16)
        
        def _on_change(e):
            val = e.new_value
            lbl.text = f"{label}: {val:.2f}"
            self._apply_rot(label.lower(), val)
        
        s.on_change = _on_change
        row.add(lbl)
        row.add(s)
        panel.add(row)
        return s

    def _apply_rot(self, axis, val):
        # 直接修改 anime.data 中的数据
        anime = self.game.bones_ctrl.body.anime_ctrl
        if self.current_action in anime.data:
            frames = anime.data[self.current_action]
            if self.current_frame < len(frames):
                frame_data = frames[self.current_frame]
                if self.selected_bone not in frame_data:
                    frame_data[self.selected_bone] = [0.0, 0.0, 0.0]
                idx = 0 if axis=='rx' else (1 if axis=='ry' else 2)
                frame_data[self.selected_bone][idx] = val
        
        # 实时更新显示骨骼 (不等待 update 循环)
        bone = self.game.bones_ctrl.body.skeleton.bones.get(self.selected_bone)
        if bone: setattr(bone, axis, val)

    def _update_sliders_from_bone(self):
        anime = self.game.bones_ctrl.body.anime_ctrl
        frames = anime.data.get(self.current_action, [])
        if self.current_frame < len(frames):
            rots = frames[self.current_frame].get(self.selected_bone, [0.0, 0.0, 0.0])
            self.slider_rx.value = rots[0]
            self.slider_ry.value = rots[1]
            self.slider_rz.value = rots[2]

    def _make_act_cb(self, act, btn_ref):
        def cb(e):
            self.current_action = act
            # 切换动作时，暂停动画播放，完全静态
            self.game.bones_ctrl.body.anime_ctrl.play(act, speed=0.0, loop=False)
            # 强制设置到第0帧
            self.game.bones_ctrl.body.anime_ctrl.frame_index = 0.0
            self._update_sliders_from_bone()
            # 强制刷新一次骨骼姿态
            self.game.bones_ctrl.body.anime_ctrl.update(self.game.bones_ctrl.body.skeleton, 0)
            print(f"[Panel] Selected Action: {act}")
        return cb

    def _make_frame_cb(self, idx):
        def cb(e):
            self.current_frame = idx
            self.game.bones_ctrl.body.anime_ctrl.frame_index = float(idx)
            self._update_sliders_from_bone()
            # 强制刷新姿态，应用当前帧数据
            self.game.bones_ctrl.body.anime_ctrl.update(self.game.bones_ctrl.body.skeleton, 0)
        return cb

    def save_data(self, e):
        base = os.path.dirname(os.path.abspath(__file__))
        path = os.path.abspath(os.path.join(base, "../player/sports/moveanime/bones_data.json"))
        data = self.game.bones_ctrl.body.anime_ctrl.data
        try:
            with open(path, 'w') as f: json.dump(data, f)
            self.tester_feedback = "Saved!"
        except Exception as err:
            self.tester_feedback = f"Err: {err}"

    def on_key_press(self, key):
        pass
