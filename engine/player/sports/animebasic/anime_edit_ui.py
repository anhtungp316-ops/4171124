import arcade
import arcade.gui
from .anime_edit_logic import ACTION_NAMES

class AnimeEditUI:
    def __init__(self, window, logic):
        self.window = window
        self.logic = logic
        self.manager = arcade.gui.UIManager()
        self.manager.enable()
        
        self.slider_rx = None
        self.slider_ry = None
        self.slider_rz = None
        self.lbl_rx = None
        self.lbl_ry = None
        self.lbl_rz = None
        
        self.scroll_index = 0
        self.max_visible_actions = 10 # 獨立編輯器高度大，可以多顯示幾個
        self.action_btn_container = None
        
        self.setup_ui()

    def setup_ui(self):
        root = arcade.gui.UIAnchorLayout()
        self.manager.add(root)

        # --- A. 動作列表 (左上角手動滾動) ---
        list_box = arcade.gui.UIBoxLayout(vertical=True, space_between=2, align="left")
        list_box.add(arcade.gui.UILabel(text="Action List:", font_size=12, bold=True))
        
        # 上翻頁
        btn_up = self.create_flat_button("▲", width=120, height=15)
        btn_up.on_click = lambda e: self.scroll_action_list(-1)
        list_box.add(btn_up)
        
        # 內容容器
        self.action_btn_container = arcade.gui.UIBoxLayout(vertical=True, space_between=2, align="left")
        self.refresh_action_list()
        list_box.add(self.action_btn_container)
        
        # 下翻頁
        btn_down = self.create_flat_button("▼", width=120, height=15)
        btn_down.on_click = lambda e: self.scroll_action_list(1)
        list_box.add(btn_down)
        
        root.add(list_box, anchor_x="left", anchor_y="top", align_x=20, align_y=-20)

        # --- B. 攝像機控制 ---
        h_box_cam = arcade.gui.UIBoxLayout(vertical=False, space_between=10)
        h_box_cam.add(arcade.gui.UILabel(text="Camera Yaw:", font_size=12))
        cam_slider = arcade.gui.UISlider(value=0.6, min_value=-3.14, max_value=3.14, width=300, height=20)
        cam_slider.on_change = self.on_camera_yaw_change
        h_box_cam.add(cam_slider)
        root.add(h_box_cam, anchor_x="center", anchor_y="top", align_y=-10)

        # --- C. 幀 & 保存 ---
        v_box_left = arcade.gui.UIBoxLayout(vertical=True, space_between=10)
        v_box_left.add(arcade.gui.UILabel(text="Frames:", font_size=12, bold=True))
        for i in range(6):
            btn = self.create_flat_button(f"Frame {i}", width=90)
            btn.on_click = self.make_frame_callback(i)
            v_box_left.add(btn)
        
        save_btn = self.create_flat_button("SAVE", width=90, bg_color=arcade.color.DARK_RED)
        save_btn.on_click = lambda e: self.logic.save_data()
        v_box_left.add(save_btn)
        root.add(v_box_left, anchor_x="left", anchor_y="bottom", align_x=20, align_y=20)

        # --- D. 旋轉滑塊 ---
        v_box_right = arcade.gui.UIBoxLayout(vertical=True, space_between=15)
        v_box_right.add(arcade.gui.UILabel(text="Rotation Control", font_size=12, text_color=arcade.color.YELLOW))
        
        self.lbl_rx = arcade.gui.UILabel(text="RX: 0.00", font_size=10)
        self.slider_rx = arcade.gui.UISlider(value=0, min_value=-3.14, max_value=3.14, width=150, height=20)
        self.slider_rx.on_change = lambda e: self.on_rot_change('rx', e.new_value)
        v_box_right.add(self.lbl_rx)
        v_box_right.add(self.slider_rx)
        
        self.lbl_ry = arcade.gui.UILabel(text="RY: 0.00", font_size=10)
        self.slider_ry = arcade.gui.UISlider(value=0, min_value=-3.14, max_value=3.14, width=150, height=20)
        self.slider_ry.on_change = lambda e: self.on_rot_change('ry', e.new_value)
        v_box_right.add(self.lbl_ry)
        v_box_right.add(self.slider_ry)
        
        self.lbl_rz = arcade.gui.UILabel(text="RZ: 0.00", font_size=10)
        self.slider_rz = arcade.gui.UISlider(value=0, min_value=-3.14, max_value=3.14, width=150, height=20)
        self.slider_rz.on_change = lambda e: self.on_rot_change('rz', e.new_value)
        v_box_right.add(self.lbl_rz)
        v_box_right.add(self.slider_rz)

        root.add(v_box_right, anchor_x="right", anchor_y="center", align_x=-20)

    # --- 滾動邏輯 ---
    def scroll_action_list(self, delta):
        new_index = self.scroll_index + delta
        max_idx = max(0, len(ACTION_NAMES) - self.max_visible_actions)
        if 0 <= new_index <= max_idx:
            self.scroll_index = new_index
            self.refresh_action_list()

    def refresh_action_list(self):
        self.action_btn_container.clear()
        start = self.scroll_index
        end = min(start + self.max_visible_actions, len(ACTION_NAMES))
        
        for i in range(start, end):
            act = ACTION_NAMES[i]
            color = arcade.color.DARK_GREEN if act == self.logic.current_action else arcade.color.DARK_BLUE
            btn = self.create_flat_button(act, width=120, height=22, bg_color=color)
            btn.on_click = self._make_action_callback(act)
            self.action_btn_container.add(btn)

    def draw(self):
        self.manager.draw()

    # 樣式修復
    def create_flat_button(self, text, width=100, height=30, bg_color=arcade.color.DARK_BLUE):
        style = {
            "normal": {"font_size": 10, "font_name": ("Arial",), "font_color": arcade.color.WHITE, "bg_color": bg_color},
            "hover": {"font_size": 10, "font_name": ("Arial",), "font_color": arcade.color.WHITE, "bg_color": arcade.color.BLUE},
            "press": {"font_size": 10, "font_name": ("Arial",), "font_color": arcade.color.GRAY, "bg_color": arcade.color.BLACK},
            "disabled": {"bg_color": arcade.color.GRAY, "font_color": arcade.color.DARK_GRAY}
        }
        return arcade.gui.UIFlatButton(text=text, width=width, height=height, style=style)

    def update_sliders(self):
        rots = self.logic.get_current_bone_rotation()
        self.slider_rx.value = rots[0]
        self.slider_ry.value = rots[1]
        self.slider_rz.value = rots[2]
        
        self.lbl_rx.text = f"RX: {rots[0]:.2f}"
        self.lbl_ry.text = f"RY: {rots[1]:.2f}"
        self.lbl_rz.text = f"RZ: {rots[2]:.2f}"

    def on_camera_yaw_change(self, e):
        self.logic.skeleton.camera_yaw = e.new_value

    def _make_action_callback(self, action):
        def cb(event):
            self.logic.current_action = action
            self.logic.apply_current_frame_to_skeleton()
            self.update_sliders()
            self.refresh_action_list() # 更新選中高亮
            print(f"[UI] Action selected: {action}")
        return cb

    def make_frame_callback(self, idx):
        def cb(e):
            self.logic.current_frame = idx
            self.logic.apply_current_frame_to_skeleton()
            self.update_sliders()
        return cb

    def on_rot_change(self, axis, value):
        self.logic.update_bone_rotation(axis, value)
        if axis == 'rx': self.lbl_rx.text = f"RX: {value:.2f}"
        if axis == 'ry': self.lbl_ry.text = f"RY: {value:.2f}"
        if axis == 'rz': self.lbl_rz.text = f"RZ: {value:.2f}"
