a# -*- coding: utf-8 -*-
import pyautogui
import keyboard
import os
import cv2
import numpy as np

# --- 配置区 ---
# 模板所在的文件夹
TEMPLATE_FOLDER = "templates"
# 二值化阈值 (0-255)，必须与生成器中的值保持一致
BINARIZE_THRESHOLD = 220
# 图像匹配的置信度 (0.0 - 1.0)，建议0.8以上
CONFIDENCE = 0.9
# 滑动参数
SWIPE_DURATION = 0.2
SWIPE_DISTANCE_X = 400
SWIPE_OFFSET_X = 150

# --- 全局变量 ---
last_a_pos = None


def find_single_option(option_char, binarized_screen):
    """
    【已优化】在给定的二值化屏幕上只寻找一个指定的模板。
    :param option_char: 要寻找的选项字母, e.g., 'A'
    :param binarized_screen: 预先处理好的二值化屏幕截图
    :return: 找到的坐标 Point(x,y) 或 None
    """
    template_path = os.path.join(TEMPLATE_FOLDER, f"{option_char}.png")

    if not os.path.exists(template_path):
        return None

    try:
        template = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
        if template is None:
            print(f"警告: 无法读取模板文件 {template_path}")
            return None

        w, h = template.shape[::-1]
        res = cv2.matchTemplate(binarized_screen, template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)

        if max_val >= CONFIDENCE:
            top_left = max_loc
            center_x = top_left[0] + w // 2
            center_y = top_left[1] + h // 2
            pos = pyautogui.Point(center_x, center_y)
            print(f" -> 找到模板 '{option_char}' 在坐标: {pos} (置信度: {max_val:.2f})")
            return pos

    except Exception as e:
        print(f"使用OpenCV匹配模板 '{option_char}' 时出错: {e}")

    return None


def process_action(action_type, option_char=None):
    """
    【已优化】统一处理所有按键动作。
    点击时只搜寻单个目标，滑动时按需搜索。
    """
    global last_a_pos
    print(f"\n--- 收到动作: {action_type} {'(' + option_char + ')' if option_char else ''} ---")

    # 1. 动作开始时，截取并处理一次屏幕，供后续使用
    screenshot = pyautogui.screenshot()
    screen_np = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    gray_screen = cv2.cvtColor(screen_np, cv2.COLOR_BGR2GRAY)
    _, binarized_screen = cv2.threshold(gray_screen, BINARIZE_THRESHOLD, 255, cv2.THRESH_BINARY)

    # 2. 根据动作类型执行不同逻辑
    if action_type == 'answer':
        # 只寻找当前按键对应的模板
        pos = find_single_option(option_char, binarized_screen)
        if pos:
            pyautogui.click(pos)
            print(f"成功点击选项 '{option_char}'。")
            if option_char == 'A':
                last_a_pos = pos
        else:
            print(f"错误：请求点击 '{option_char}'，但在屏幕上未找到该模板。")

    elif action_type == 'swipe':
        # 滑动时，需要优先寻找 'C'
        print("寻找 'C' 作为滑动起点...")
        anchor_pos = find_single_option('C', binarized_screen)

        if anchor_pos:
            print("使用 'C' 的位置作为滑动起点。")
        elif last_a_pos:
            anchor_pos = last_a_pos
            print("未找到 'C'，使用上一次 'A' 的位置作为备用滑动起点。")
        else:
            # 如果连 'A' 的历史位置都没有，再尝试从屏幕上现找 'A'
            print("无历史 'A' 位置记录，尝试立即寻找 'A'...")
            anchor_pos = find_single_option('A', binarized_screen)

        if anchor_pos:
            start_x = anchor_pos.x + SWIPE_OFFSET_X
            start_y = anchor_pos.y
            end_x = start_x - SWIPE_DISTANCE_X if option_char == 'next' else start_x + SWIPE_DISTANCE_X

            pyautogui.moveTo(start_x, start_y)
            pyautogui.dragTo(end_x, start_y, duration=SWIPE_DURATION, button='left')
            print(f"已模拟【{'下一题' if option_char == 'next' else '上一题'}】操作。")
        else:
            print("错误：无法执行滑动，找不到可作为起点的选项 ('C' 或 'A')。")

    print("--- 动作处理完毕 ---")


def main():
    """主函数"""
    if not os.path.exists(TEMPLATE_FOLDER) or not os.listdir(TEMPLATE_FOLDER):
        print("!!! 警告：'templates' 文件夹为空或不存在。 !!!")
        print("请先运行 `create_templates.py` 来生成模板文件。")
        return

    print("\n\n==================== 微信答题助手 (最终优化版) ====================")
    print("热键说明:")
    print("  - A, B, C, D    : 选择对应答案 (按需查找，速度最快)")
    print("  - 右方向键 / 空格 / 回车 : 下一题")
    print("  - 左方向键        : 上一题")
    print("  - 按下 ESC 键退出本程序")
    print("======================================================================")

    for char in ['a', 'b', 'c', 'd']:
        keyboard.add_hotkey(char, lambda c=char: process_action('answer', option_char=c.upper()))

    keyboard.add_hotkey('right', lambda: process_action('swipe', option_char='next'))
    keyboard.add_hotkey('space', lambda: process_action('swipe', option_char='next'))
    keyboard.add_hotkey('enter', lambda: process_action('swipe', option_char='next'))
    keyboard.add_hotkey('left', lambda: process_action('swipe', option_char='prev'))

    keyboard.wait('esc')
    print("\n检测到 ESC 键，程序即将退出...")


if __name__ == "__main__":
    main()