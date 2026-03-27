# image_processor.py（增强版本）
import os
import math
from PIL import Image, ImageEnhance, ImageOps, ImageDraw, ImageFont

class ImageBatchProcessor:
    """基础图片批量处理器：支持缩放、灰度化、增强、格式转换、去阴影"""
    def __init__(self, input_dir, output_dir, process_type=None):
        self.input_dir = input_dir
        self.process_type = process_type
        
        # 自动生成输出目录（如果未指定）
        if not output_dir and process_type:
            input_dir_abs = os.path.abspath(input_dir)
            output_dir = f"{input_dir_abs}_{process_type}"
        
        self.output_dir = output_dir
        
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 统计信息
        self.stats = {
            "total": 0,
            "success": 0,
            "failed": []
        }

    def _get_processed_filename(self, original_name, process_type, **kwargs):
        """生成处理后的文件名"""
        name, ext = os.path.splitext(original_name)
        ext = ext.lower()
        
        if process_type == "resize":
            width = kwargs.get("width", 0)
            height = kwargs.get("height", 0)
            return f"{name}_resize_{width}_{height}{ext}"
        elif process_type == "grayscale":
            width = kwargs.get("width", 0)
            height = kwargs.get("height", 0)
            return f"{name}_grayscale_{width}_{height}{ext}"
        elif process_type == "enhance":
            brightness = kwargs.get("brightness", 1.0)
            contrast = kwargs.get("contrast", 1.0)
            return f"{name}_enhance_{brightness:.1f}_{contrast:.1f}{ext}"
        elif process_type == "convert":
            target_format = kwargs.get("target_format", "jpg")
            original_ext = ext.lstrip(".")
            return f"{name}_convert_{original_ext}.{target_format}"
        elif process_type == "remove-shadow":
            return f"{name}_removeshadow{ext}"
        elif process_type == "fix-orientation":
            return f"{name}_fixorientation{ext}"
        elif process_type == "watermark":
            return f"{name}_watermark{ext}"
        else:
            return f"{name}_{process_type}{ext}"


    def resize_image(self, img_path, target_width=None, target_height=None, scale=None):
        """缩放图片"""
        try:
            img = Image.open(img_path)
            
            original_width, original_height = img.size
            
            # 计算目标尺寸
            if scale is not None:
                # 按比例缩放
                new_width = int(original_width * scale)
                new_height = int(original_height * scale)
            elif target_width and target_height:
                # 严格按照指定尺寸缩放（可能拉伸）
                new_width = target_width
                new_height = target_height
            elif target_width:
                # 指定宽度，高度按比例计算
                ratio = target_width / original_width
                new_width = target_width
                new_height = int(original_height * ratio)
            elif target_height:
                # 指定高度，宽度按比例计算
                ratio = target_height / original_height
                new_width = int(original_width * ratio)
                new_height = target_height
            else:
                new_width, new_height = original_width, original_height
            
            # 使用高质量重采样
            resized_img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            img.close()
            return resized_img, new_width, new_height
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 缩放失败：{str(e)}")
            return None, 0, 0

    def grayscale_image(self, img_path):
        """灰度化处理"""
        try:
            img = Image.open(img_path)
            
            gray_img = img.convert("L")
            width, height = img.size
            img.close()
            return gray_img, width, height
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 灰度化失败：{str(e)}")
            return None, 0, 0

    def enhance_image(self, img_path, brightness=1.0, contrast=1.0):
        """亮度和对比度增强"""
        try:
            # 参数验证
            if not (0.1 <= brightness <= 5.0) or not (0.1 <= contrast <= 5.0):
                raise ValueError(f"亮度/对比度值必须在0.1-5.0范围内（当前：亮度={brightness}, 对比度={contrast}）")
            
            img = Image.open(img_path)
            
            # 转换为RGB模式以支持所有图像处理
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            
            # 调整亮度
            if brightness != 1.0:
                brightness_enhancer = ImageEnhance.Brightness(img)
                img = brightness_enhancer.enhance(brightness)
            
            # 调整对比度
            if contrast != 1.0:
                contrast_enhancer = ImageEnhance.Contrast(img)
                img = contrast_enhancer.enhance(contrast)
            
            return img
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 增强失败：{str(e)}")
            return None

    def convert_image(self, img_path, target_format="jpg"):
        """图片格式转换"""
        try:
            img = Image.open(img_path)
            
            # PNG转JPG需要处理透明通道
            if target_format.lower() in ["jpg", "jpeg"]:
                if img.mode in ("RGBA", "LA"):
                    # 创建白色背景
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    # 将alpha通道作为掩码
                    if img.mode == "RGBA":
                        background.paste(img, mask=img.split()[3])
                    else:
                        background.paste(img, mask=img.split()[1])
                    img = background
                elif img.mode != "RGB":
                    # 转换为RGB模式
                    img = img.convert("RGB")
            
            return img
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 格式转换失败：{str(e)}")
            return None

    def remove_shadow(self, img_path):
        """阴影去除与亮度均匀化（使用Pillow简单实现）"""
        try:
            img = Image.open(img_path)
            
            # 转换为RGB模式
            if img.mode != "RGB":
                img = img.convert("RGB")
            
            # 分离通道
            r, g, b = img.split()
            
            # 对每个通道进行直方图均衡化
            r_eq = ImageOps.equalize(r)
            g_eq = ImageOps.equalize(g)
            b_eq = ImageOps.equalize(b)
            
            # 合并通道
            eq_img = Image.merge("RGB", (r_eq, g_eq, b_eq))
            
            # 应用轻微的亮度增强
            brightness_enhancer = ImageEnhance.Brightness(eq_img)
            result_img = brightness_enhancer.enhance(1.2)
            
            img.close()
            return result_img
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 阴影去除失败：{str(e)}")
            return None

    def watermark_image(self, img_path, text="Watermark", position="bottom-right", font_size=36, opacity=0.5, color=(255, 255, 255), rotation=0):
        """添加文字水印"""
        try:
            if not (0 <= opacity <= 1):
                raise ValueError(f"透明度值必须在0~1范围内（当前：{opacity}）")
            if not (0 <= rotation <= 360):
                raise ValueError(f"旋转角度必须在0~360度范围内（当前：{rotation}）")
            
            img = Image.open(img_path)
            
            if img.mode != "RGBA":
                img = img.convert("RGBA")
            
            width, height = img.size
            
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
            except:
                try:
                    font = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSans.ttf", font_size)
                except:
                    font = ImageFont.load_default()
            
            temp_img = Image.new("RGBA", img.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(temp_img)
            
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            rotated_text = Image.new("RGBA", (text_width + 10, text_height + 10), (0, 0, 0, 0))
            rotated_draw = ImageDraw.Draw(rotated_text)
            
            outline_color = (0, 0, 0, int(255 * opacity))
            for adj_x in range(-2, 3):
                for adj_y in range(-2, 3):
                    if adj_x != 0 or adj_y != 0:
                        rotated_draw.text((5 + adj_x, 5 + adj_y), text, font=font, fill=outline_color)
            
            text_color = (color[0], color[1], color[2], int(255 * opacity))
            rotated_draw.text((5, 5), text, font=font, fill=text_color)
            
            if rotation != 0:
                rotated_text = rotated_text.rotate(-rotation, expand=True, center=(rotated_text.width // 2, rotated_text.height // 2))
            
            rotated_width, rotated_height = rotated_text.size
            
            margin = 20
            max_x = width - rotated_width - margin
            max_y = height - rotated_height - margin
            
            if max_x < margin or max_y < margin:
                scale = min((width - 2 * margin) / rotated_width, (height - 2 * margin) / rotated_height)
                if scale < 1:
                    new_rotated_width = int(rotated_width * scale)
                    new_rotated_height = int(rotated_height * scale)
                    rotated_text = rotated_text.resize((new_rotated_width, new_rotated_height), Image.Resampling.LANCZOS)
                    rotated_width, rotated_height = rotated_text.size
                    max_x = width - rotated_width - margin
                    max_y = height - rotated_height - margin
            
            if position == "top-left":
                x = margin
                y = margin
            elif position == "top-right":
                x = max_x
                y = margin
            elif position == "bottom-left":
                x = margin
                y = max_y
            elif position == "bottom-right":
                x = max_x
                y = max_y
            elif position == "center":
                x = (width - rotated_width) // 2
                y = (height - rotated_height) // 2
            else:
                x = max_x
                y = max_y
            
            x = max(margin, min(x, width - rotated_width - margin))
            y = max(margin, min(y, height - rotated_height - margin))
            
            watermarked = Image.new("RGBA", img.size, (0, 0, 0, 0))
            watermarked.paste(rotated_text, (int(x), int(y)), rotated_text)
            
            result = Image.alpha_composite(img, watermarked)
            
            return result
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 水印添加失败：{str(e)}")
            return None

    def process(self, process_type, resize_w=800, resize_h=600, scale=None, brightness=1.0, contrast=1.0, target_format="jpg", watermark_text="Watermark", watermark_position="bottom-right", watermark_size=36, watermark_opacity=0.5, watermark_color="255,255,255", watermark_rotation=0):
        """批量处理图片"""
        supported_formats = (".jpg", ".jpeg", ".png", ".bmp", ".gif")
        
        for filename in os.listdir(self.input_dir):
            self.stats["total"] += 1
            img_path = os.path.join(self.input_dir, filename)
            
            if not filename.lower().endswith(supported_formats):
                self.stats["failed"].append(f"{img_path} - 非图片文件，跳过")
                continue
            
            processed_img = None
            new_filename = None
            
            if process_type == "resize":
                processed_img, width, height = self.resize_image(img_path, resize_w, resize_h, scale)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type, width=width, height=height)
            elif process_type == "grayscale":
                processed_img, width, height = self.grayscale_image(img_path)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type, width=width, height=height)
            elif process_type == "enhance":
                processed_img = self.enhance_image(img_path, brightness, contrast)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type, brightness=brightness, contrast=contrast)
            elif process_type == "convert":
                processed_img = self.convert_image(img_path, target_format)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type, target_format=target_format)
                    name, _ = os.path.splitext(new_filename)
                    new_filename = f"{name}.{target_format.lower()}"
            elif process_type == "remove-shadow":
                processed_img = self.remove_shadow(img_path)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type)
            elif process_type == "fix-orientation":
                processed_img = Image.open(img_path)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type)
            elif process_type == "watermark":
                try:
                    color_parts = watermark_color.split(",")
                    if len(color_parts) == 3:
                        color = tuple(int(c.strip()) for c in color_parts)
                    else:
                        color = (255, 255, 255)
                except:
                    color = (255, 255, 255)
                
                processed_img = self.watermark_image(img_path, watermark_text, watermark_position, watermark_size, watermark_opacity, color, watermark_rotation)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type)
            else:
                self.stats["failed"].append(f"{img_path} - 不支持的处理类型：{process_type}")
                continue
            
            if processed_img and new_filename:
                save_path = os.path.join(self.output_dir, new_filename)
                if new_filename.lower().endswith((".jpg", ".jpeg")):
                    if processed_img.mode == "RGBA":
                        background = Image.new("RGB", processed_img.size, (255, 255, 255))
                        background.paste(processed_img, mask=processed_img.split()[3])
                        processed_img = background
                    processed_img.save(save_path, quality=95, subsampling=0)
                else:
                    processed_img.save(save_path)
                self.stats["success"] += 1

        print("===== 处理报告 =====")
        print(f"总文件数：{self.stats['total']}")
        print(f"成功数：{self.stats['success']}")
        print(f"失败数：{len(self.stats['failed'])}")
        if self.stats["failed"]:
            print("失败详情：")
            for err in self.stats["failed"]:
                print(f"  - {err}")