import arcade
import arcade.gui
from player.sports.animebasic.anime_edit_logic import ACTION_NAMES

class BonesForEditUI:
    """
    负责骨骼编辑器的界面布局与控件管理
    """
    def __init__(self, controller):
        self.controller = controller
        self.manager = arcade.gui.UIManager()
        self.manager.enable()
        
        # 控件引用
        self.slider_rx = None
        self.slider_ry = None
        self.slider_rz = None
        self.trauma_labels = {}
        
        self.setup_ui()

    def setup_ui(self):
        root = arcade.gui.UIAnchorLayout()
        self.manager.add(root)
        
        # =================================================
        # 1. Tester UI (右上 - 状态监控)
        # =================================================
        status_box = arcade.gui.UIBoxLayout(vertical=True, space_between=2, align="right")
        status_box.add(arcade.gui.UILabel(text="[ DAMAGE TESTER ]", font_size=12, text_color=arcade.color.YELLOW, bold=True))
        
        trauma_parts = self.controller.game.player_trauma.parts.keys()
        for key in trauma_parts:
            lbl = arcade.gui.UILabel(text=f"{key}: OK", font_size=9, text_color=arcade.color.GREEN, width=120, align="right")
            self.trauma_labels[key] = lbl
            status_box.add(lbl)
            
        root.add(status_box, anchor_x="right", anchor_y="top", align_x=-10, align_y=-10)
        
        # =================================================
        # 2. Anime UI - 动作列表 (右侧中部)
        # =================================================
        anime_panel = arcade.gui.UIBoxLayout(vertical=True, space_between=5, align="left")
        
        # A. 标题
        header = arcade.gui.UIBoxLayout(vertical=False, space_between=10)
        header.add(arcade.gui.UILabel(text="[ ANIME EDIT ]", font_size=12, bold=True))
        # 保存按钮放在顶部更方便
        save_btn = self._create_btn("SAVE JSON", width=80, height=20, color=arcade.color.DARK_RED)
        save_btn.on_click = self.controller.save_data
        header.add(save_btn)
        anime_panel.add(header)
        
        # B. 动作按钮 (4列布局)
        actions_container = arcade.gui.UIBoxLayout(vertical=True, space_between=2, align="left")
        actions_container.add(arcade.gui.UILabel(text="Actions:", font_size=10, text_color=arcade.color.GRAY))
        
        current_row = arcade.gui.UIBoxLayout(vertical=False, space_between=4)
        col_count = 0
        
        for act in ACTION_NAMES:
            # 获取当前选中状态来决定颜色
            color = arcade.color.DARK_GREEN if act == self.controller.current_action else arcade.color.DARK_BLUE
            
            btn = self._create_btn(act, width=85, height=22, color=color)
            # 绑定控制器回调
            btn.on_click = self.controller.make_act_cb(act, btn)
            current_row.add(btn)
            col_count += 1
            
            if col_count >= 4:
                actions_container.add(current_row)
                current_row = arcade.gui.UIBoxLayout(vertical=False, space_between=4)
                col_count = 0
        
        if col_count > 0:
            actions_container.add(current_row)
            
        anime_panel.add(actions_container)
        
        # 锚定到右侧中部
        root.add(anime_panel, anchor_x="right", anchor_y="center", align_x=-20, align_y=-40)

        # =================================================
        # 3. Anime UI - 控制面板 (右下角 - 左移)
        # =================================================
        controls_box = arcade.gui.UIBoxLayout(vertical=True, space_between=8, align="left")
        controls_box.add(arcade.gui.UILabel(text="--- Controls ---", font_size=10, text_color=arcade.color.GRAY))
        
        # C. 帧选择
        frame_row = arcade.gui.UIBoxLayout(vertical=False, space_between=6)
        frame_row.add(arcade.gui.UILabel(text="Frame:", font_size=10, width=40))
        for i in range(6):
            b = self._create_btn(str(i), width=25, height=20)
            b.on_click = self.controller.make_frame_cb(i)
            frame_row.add(b)
        controls_box.add(frame_row)
        
        # D. 旋转控制
        controls_box.add(arcade.gui.UILabel(text="Bone Rotation:", font_size=10, text_color=arcade.color.YELLOW))
        self.slider_rx = self._add_slider(controls_box, "RX")
        self.slider_ry = self._add_slider(controls_box, "RY")
        self.slider_rz = self._add_slider(controls_box, "RZ")
        
        # 锚定到右下角，并保留之前的布局修复 (左移 120px -> align_x -140)
        root.add(controls_box, anchor_x="right", anchor_y="bottom", align_x=-140, align_y=10)

    def draw(self):
        self.manager.draw()

    def update_trauma_labels(self):
        trauma = self.controller.game.player_trauma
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

    def update_sliders(self, rots):
        """更新滑块值（不触发逻辑回调循环，因为slider值改变是UI层面的）"""
        self.slider_rx.value = rots[0]
        self.slider_ry.value = rots[1]
        self.slider_rz.value = rots[2]

    # --- 内部辅助 ---
    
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
            # 调用控制器逻辑
            self.controller.apply_rot(label.lower(), val)
            
        s.on_change = _on_change
        row.add(lbl)
        row.add(s)
        panel.add(row)
        return s
