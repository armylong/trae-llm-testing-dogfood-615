import click
from internal.business.image_processor import ImageBatchProcessor

@click.command(name='image_processor')
@click.option('--input', '-i', type=str, default='', help='输入目录路径')
@click.option('--output', '-o', type=str, default='', help='输出目录路径（未指定则自动生成）')
@click.option('--type', '-t', type=str, default='resize', help='处理类型：resize（缩放）/grayscale（灰度化）/enhance（增强）/convert（转换）/remove-shadow（去阴影）/fix-orientation（修复方向）/watermark（文字水印）')
@click.option('--width', '-w', type=int, default=800, help='缩放目标宽度（仅resize生效）')
@click.option('--height', '-H', type=int, default=600, help='缩放目标高度（仅resize生效）')
@click.option('--scale', '-s', type=float, default=None, help='缩放比例（优先级高于width/height，仅resize生效，如0.5表示缩放到50%）')
@click.option('--brightness', '-b', type=float, default=1.0, help='亮度值（仅enhance生效，范围0.1-5.0，默认1.0）')
@click.option('--contrast', '-c', type=float, default=1.0, help='对比度值（仅enhance生效，范围0.1-5.0，默认1.0）')
@click.option('--target-format', '-f', type=str, default='jpg', help='目标格式（仅convert生效，可选jpg/png）')
@click.option('--watermark-text', type=str, default='', help='水印文字内容（仅watermark生效）')
@click.option('--watermark-position', type=str, default='bottom-right', help='水印位置（仅watermark生效，可选top-left/top-right/bottom-left/bottom-right/center）')
@click.option('--watermark-size', type=int, default=32, help='水印字体大小（仅watermark生效，默认32）')
@click.option('--watermark-opacity', type=float, default=0.5, help='水印透明度（仅watermark生效，范围0-1，默认0.5）')
@click.option('--watermark-color', type=str, default='255,255,255', help='水印颜色RGB（仅watermark生效，格式如255,255,255表示白色，默认白色）')
@click.option('--watermark-rotation', type=float, default=0, help='水印旋转角度（仅watermark生效，范围0-360，默认0）')
def image_processor_handler(input, output, type, width, height, scale, brightness, contrast, target_format,
                           watermark_text, watermark_position, watermark_size, watermark_opacity, watermark_color, watermark_rotation):
    """图片批量处理"""
    processor = ImageBatchProcessor(input_dir=input, output_dir=output, process_type=type)
    processor.process(
        process_type=type,
        resize_w=width,
        resize_h=height,
        scale=scale,
        brightness=brightness,
        contrast=contrast,
        target_format=target_format,
        watermark_text=watermark_text,
        watermark_position=watermark_position,
        watermark_size=watermark_size,
        watermark_opacity=watermark_opacity,
        watermark_color=watermark_color,
        watermark_rotation=watermark_rotation
    )
    return processor.stats
