#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成 HighLight 应用图标

使用 Pillow 库生成一个简单的应用图标
"""

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("请先安装 Pillow: pip install Pillow")
    exit(1)

import os

def create_highlight_icon():
    """创建HighLight应用图标"""
    
    # 创建多个尺寸
    sizes = [256, 128, 64, 48, 32, 16]
    images = []
    
    for size in sizes:
        # 创建图像
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # 绘制渐变背景（模拟光谱）
        for i in range(size):
            # 彩虹渐变
            ratio = i / size
            if ratio < 0.2:
                r, g, b = 148, 0, 211  # 紫色
            elif ratio < 0.4:
                r, g, b = 0, 0, 255    # 蓝色
            elif ratio < 0.5:
                r, g, b = 0, 255, 255  # 青色
            elif ratio < 0.6:
                r, g, b = 0, 255, 0    # 绿色
            elif ratio < 0.75:
                r, g, b = 255, 255, 0  # 黄色
            elif ratio < 0.9:
                r, g, b = 255, 165, 0  # 橙色
            else:
                r, g, b = 255, 0, 0    # 红色
                
            draw.line([(i, 0), (i, size)], fill=(r, g, b, 255))
        
        # 绘制圆角矩形边框
        margin = size // 10
        corner_radius = size // 6
        
        # 添加半透明白色覆盖层
        overlay = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        
        # 绘制一个简化的光谱曲线图标
        if size >= 32:
            # 绘制波浪线（代表光谱曲线）
            points = []
            import math
            for x in range(margin, size - margin):
                progress = (x - margin) / (size - 2 * margin)
                y = int(size / 2 + math.sin(progress * 4 * math.pi) * (size / 4 - margin))
                points.append((x, y))
            
            if len(points) > 1:
                overlay_draw.line(points, fill=(255, 255, 255, 200), width=max(2, size // 32))
        
        # 绘制"HL"文字
        if size >= 48:
            try:
                font_size = size // 3
                # 尝试使用系统字体
                try:
                    font = ImageFont.truetype("arial.ttf", font_size)
                except:
                    font = ImageFont.load_default()
                    
                text = "HL"
                # 获取文字边界框
                bbox = draw.textbbox((0, 0), text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                
                x = (size - text_width) // 2
                y = (size - text_height) // 2
                
                # 绘制文字阴影
                overlay_draw.text((x+1, y+1), text, font=font, fill=(0, 0, 0, 100))
                # 绘制文字
                overlay_draw.text((x, y), text, font=font, fill=(255, 255, 255, 230))
            except Exception as e:
                pass
        
        # 合并图层
        img = Image.alpha_composite(img, overlay)
        
        # 创建圆角效果
        mask = Image.new('L', (size, size), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle(
            [(0, 0), (size-1, size-1)], 
            radius=corner_radius, 
            fill=255
        )
        
        # 应用蒙版
        output = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        output.paste(img, mask=mask)
        
        images.append(output)
    
    # 保存为ICO文件
    icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
    images[0].save(
        icon_path,
        format='ICO',
        sizes=[(s, s) for s in sizes],
        append_images=images[1:]
    )
    
    print(f"图标已创建: {icon_path}")
    
    # 同时保存PNG版本
    png_path = os.path.join(os.path.dirname(__file__), 'icon.png')
    images[0].save(png_path, format='PNG')
    print(f"PNG版本: {png_path}")
    
    return icon_path


if __name__ == '__main__':
    create_highlight_icon()
