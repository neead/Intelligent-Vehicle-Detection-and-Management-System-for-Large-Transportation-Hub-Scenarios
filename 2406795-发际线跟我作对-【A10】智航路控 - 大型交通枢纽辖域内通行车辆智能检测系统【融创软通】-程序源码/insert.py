from app01.models import entry_Vehicle
from datetime import datetime
import os
import django

# 设置 Django 项目配置模块路径（这里要改成你项目的 settings 模块路径）
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "test1.settings")  # 如果你的项目目录叫 test1
django.setup()
# 假设这些是要插入的车辆信息（通常你可以从CSV/Excel中读取生成这个列表）
vehicle_data = [
    {"carno": "京Z678A0", "company": "A公司", "category": "car", "entry_time": datetime(2025, 4, 9, 8, 30)},
    {"carno": "京Z6A890", "company": "A公司", "category": "bus", "entry_time": datetime(2025, 4, 9, 9, 15)},
    {"carno": "京Z678X0", "company": "C公司", "category": "truck", "entry_time": datetime(2025, 4, 9, 10, 0)},
]

# 构造模型对象列表
vehicles = [entry_Vehicle(**data) for data in vehicle_data]

# 使用bulk_create批量插入数据库
entry_Vehicle.objects.bulk_create(vehicles)

print("批量插入完成！")
