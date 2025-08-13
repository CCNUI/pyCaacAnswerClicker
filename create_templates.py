# -*- coding: utf-8 -*-
import os
import cv2
import numpy as np
from PIL import ImageGrab

# --- 配置区 ---
# 模板保存的文件夹
TEMPLATE_FOLDER = "templates"
# 调试图片保存的文件夹
DEBUG_FOLDER = "debug_screenshots"
# 二值化阈值 (0-255)，必须与主程序中的值保持一致
BINARIZE_THRESHOLD = 220
# 圆圈识别参数
CIRCLE_PARAM1 = 100
CIRCLE_PARAM2 = 18
CIRCLE_MIN_RADIUS = 15
CIRCLE_MAX_RADIUS = 60


def create_templates_from_clipboard():
    """
    从剪贴板读取图像，自动识别并裁剪前4个选项按钮作为模板。
    """
    print("--- 模板生成器已启动 ---")
    print("请确保您已使用截图工具 (如 Win+Shift+S) 将选项区域复制到剪贴板。")

    # 1. 从剪贴板读取图像
    try:
        clipboard_img = ImageGrab.grabclipboard()
        if clipboard_img is None:
            print("\n错误：剪贴板中没有找到图像！请先截图。")
            return
        print("成功从剪贴板读取图像。")
    except Exception as e:
        print(f"\n错误：读取剪贴板失败。{e}")
        return

    # 2. 图像预处理
    # 将Pillow图像转为OpenCV格式
    img_np = cv2.cvtColor(np.array(clipboard_img), cv2.COLOR_RGB2BGR)
    # 灰度化和二值化
    gray_img = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY)
    _, binarized_img = cv2.threshold(gray_img, BINARIZE_THRESHOLD, 255, cv2.THRESH_BINARY)

    # 创建必要的文件夹
    os.makedirs(TEMPLATE_FOLDER, exist_ok=True)
    os.makedirs(DEBUG_FOLDER, exist_ok=True)
    # 保存二值化后的调试图像
    debug_path = os.path.join(DEBUG_FOLDER, "clipboard_binarized.png")
    cv2.imwrite(debug_path, binarized_img)
    print(f"二值化后的图像已保存到 '{debug_path}' 供调试。")

    # 3. 识别圆圈
    blurred_img = cv2.GaussianBlur(binarized_img, (9, 9), 2)
    circles = cv2.HoughCircles(
        blurred_img, cv2.HOUGH_GRADIENT, dp=1.2, minDist=40,
        param1=CIRCLE_PARAM1, param2=CIRCLE_PARAM2,
        minRadius=CIRCLE_MIN_RADIUS, maxRadius=CIRCLE_MAX_RADIUS
    )

    if circles is None:
        print("\n错误：在剪贴板图像中未能识别出任何圆圈。请尝试调整截图范围或调优参数。")
        return

    # 4. 排序和裁剪
    # 按从上到下、从左到右的顺序排序
    sorted_circles = sorted(circles[0], key=lambda c: (c[1], c[0]))
    print(f"识别到 {len(sorted_circles)} 个圆圈，将按顺序生成模板...")

    option_names = ['A', 'B', 'C', 'D']

    # 根据找到的圆圈数量决定生成几个模板
    num_to_generate = min(len(sorted_circles), 4)

    for i in range(num_to_generate):
        circle = sorted_circles[i]
        center_x, center_y, radius = int(circle[0]), int(circle[1]), int(circle[2])

        # 裁剪圆圈所在的矩形区域
        x1 = max(0, center_x - radius - 2)  # 加一点点边距
        y1 = max(0, center_y - radius - 2)
        x2 = center_x + radius + 2
        y2 = center_y + radius + 2

        # 从二值化图像中裁剪，确保模板和搜索目标格式一致
        template_crop = binarized_img[y1:y2, x1:x2]

        # 保存模板文件
        template_name = f"{option_names[i]}.png"
        template_path = os.path.join(TEMPLATE_FOLDER, template_name)
        cv2.imwrite(template_path, template_crop)
        print(f" -> 已保存模板: '{template_path}'")

    print(f"\n成功生成 {num_to_generate} 个模板文件！现在可以运行主程序 quiz_helper.py 了。")


if __name__ == "__main__":
    create_templates_from_clipboard()