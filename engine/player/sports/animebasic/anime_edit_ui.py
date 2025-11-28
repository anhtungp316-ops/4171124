import arcade
import arcade.gui
from .anime_edit_logic import ACTION_NAMES

# 定义一些常用颜色
COLOR_NORMAL = arcade.color.DARK_BLUE
COLOR_HOVER = arcade.color.BLUE
COLOR_PRESS = arcade.color.NAVY_BLUE
COLOR_TEXT = arcade.color.WHITE

class AnimeEditUI:
    def __init__(self, window, logic):
        self.window = window
        self.logic = logic
        self.manager = arcade.gui.UIManager()
        self.manager.enable()
        
        # 控件引用
        self.slider_rx = None
        self.slider_ry = None
        self.slider_rz = None
        self.lbl_rx = None
        self.lbl_ry = None
        self.lbl_rz = None
        
        self.setup_ui()

    def setup_ui(self):
        root = arcade.gui.UIAnchorLayout()
        self.manager.add(root)

        # --- A. 顶部：摄像机控制 ---
        h_box_cam = arcade.gui.UIBoxLayout(vertical=False, space_between=10)
        h_box_cam.add(arcade.gui.UILabel(text="Camera Yaw:", font_size=12))
        cam_slider = arcade.gui.UISlider(value=0.6, min_value=-3.14, max_value=3.14, width=300, height=20)
        cam_slider.on_change = self.on_camera_yaw_change
        h_box_cam.add(cam_slider)
        root.add(h_box_cam, anchor_x="center", anchor_y="top", align_y=-10)

        # --- B. 底部：动作选择 (16个) ---
        v_box_bottom = arcade.gui.UIBoxLayout(vertical=True, space_between=5)
        h_row1 = arcade.gui.UIBoxLayout(vertical=False, space_between=5)
        h_row2 = arcade.gui.UIBoxLayout(vertical=False, space_between=5)
        
        for i, action in enumerate(ACTION_NAMES):
            btn = self.create_flat_button(action, width=100)
            btn.on_click = self.make_action_callback(action)
            if i < 8: h_row1.add(btn)
            else: h_row2.add(btn)
            
        v_box_bottom.add(h_row1)
        v_box_bottom.add(h_row2)
        root.add(v_box_bottom, anchor_x="center", anchor_y="bottom", align_y=30)

        # --- C. 左侧：帧选择 & 保存 ---
        v_box_left = arcade.gui.UIBoxLayout(vertical=True, space_between=10)
        for i in range(6):
            btn = self.create_flat_button(f"Frame {i}", width=90)
            btn.on_click = self.make_frame_callback(i)
            v_box_left.add(btn)
        
        save_btn = self.create_flat_button("SAVE", width=90, bg_color=arcade.color.DARK_RED)
        save_btn.on_click = lambda e: self.logic.save_data()
        v_box_left.add(save_btn)
        root.add(v_box_left, anchor_x="left", anchor_y="center", align_x=20)

        # --- D. 右侧：三轴旋转滑块 (无需骨骼选择按钮了) ---
        v_box_right = arcade.gui.UIBoxLayout(vertical=True, space_between=15)
        
        v_box_right.add(arcade.gui.UILabel(text="Rotation Control", font_size=12, text_color=arcade.color.YELLOW))
        
        # RX
        self.lbl_rx = arcade.gui.UILabel(text="RX: 0.00", font_size=10)
        self.slider_rx = arcade.gui.UISlider(value=0, min_value=-3.14, max_value=3.14, width=150, height=20)
        self.slider_rx.on_change = lambda e: self.on_rot_change('rx', e.new_value)
        v_box_right.add(self.lbl_rx)
        v_box_right.add(self.slider_rx)
        
        # RY
        self.lbl_ry = arcade.gui.UILabel(text="RY: 0.00", font_size=10)
        self.slider_ry = arcade.gui.UISlider(value=0, min_value=-3.14, max_value=3.14, width=150, height=20)
        self.slider_ry.on_change = lambda e: self.on_rot_change('ry', e.new_value)
        v_box_right.add(self.lbl_ry)
        v_box_right.add(self.slider_ry)
        
        # RZ
        self.lbl_rz = arcade.gui.UILabel(text="RZ: 0.00", font_size=10)
        self.slider_rz = arcade.gui.UISlider(value=0, min_value=-3.14, max_value=3.14, width=150, height=20)
        self.slider_rz.on_change = lambda e: self.on_rot_change('rz', e.new_value)
        v_box_right.add(self.lbl_rz)
        v_box_right.add(self.slider_rz)

        root.add(v_box_right, anchor_x="right", anchor_y="center", align_x=-20)

    # --- 辅助方法 ---
    def create_flat_button(self, text, width=100, height=30, bg_color=COLOR_NORMAL):
        style = {
            "normal": {"font_size": 10, "font_name": ("Arial",), "font_color": COLOR_TEXT, "bg_color": bg_color},
            "hover": {"font_size": 10, "font_name": ("Arial",), "font_color": COLOR_TEXT, "bg_color": arcade.color.BLUE},
            "press": {"font_size": 10, "font_name": ("Arial",), "font_color": arcade.color.GRAY, "bg_color": arcade.color.BLACK},
            "disabled": {"bg_color": arcade.color.GRAY}
        }
        return arcade.gui.UIFlatButton(text=text, width=width, height=height, style=style)

    def update_sliders(self):
        """当选中的骨骼或帧改变时，强制更新滑块位置"""
        rots = self.logic.get_current_bone_rotation()
        # 更新 Value，但不触发回调 (Arcade 3.0 通常需要手动处理，或者接受一次冗余回调)
        # 这里直接赋值，如果触发回调，update_bone_rotation 再写一次值也没关系
        self.slider_rx.value = rots[0]
        self.slider_ry.value = rots[1]
        self.slider_rz.value = rots[2]
        
        self.lbl_rx.text = f"RX: {rots[0]:.2f}"
        self.lbl_ry.text = f"RY: {rots[1]:.2f}"
        self.lbl_rz.text = f"RZ: {rots[2]:.2f}"

    # --- 事件回调 ---
    def on_camera_yaw_change(self, e):
        self.logic.skeleton.camera_yaw = e.new_value

    def make_action_callback(self, action):
        def cb(e):
            self.logic.current_action = action
            self.logic.apply_current_frame_to_skeleton()
            self.update_sliders()
        return cb

    def make_frame_callback(self, idx):
        def cb(e):
            self.logic.current_frame = idx
            self.logic.apply_current_frame_to_skeleton()
            self.update_sliders()
        return cb

    def on_rot_change(self, axis, value):
        self.logic.update_bone_rotation(axis, value)
        # 仅更新文字，无需更新滑块本身
        if axis == 'rx': self.lbl_rx.text = f"RX: {value:.2f}"
        if axis == 'ry': self.lbl_ry.text = f"RY: {value:.2f}"
        if axis == 'rz': self.lbl_rz.text = f"RZ: {value:.2f}"
