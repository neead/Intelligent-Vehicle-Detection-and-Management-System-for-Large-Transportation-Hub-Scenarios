import torch
import torch.nn as nn
import cv2
import numpy as np
import copy
import time
import os
import sys
from ultralytics.nn.tasks import attempt_load_weights
from ultralytics import YOLO
from PIL import Image, ImageDraw, ImageFont


def cv2ImgAddText(img, text, left, top, textColor=(0, 255, 0), textSize=20):
    if (isinstance(img, np.ndarray)):  #判断是否OpenCV图片类型
        img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)
    fontText = ImageFont.truetype(
        "fonts/platech.ttf", textSize, encoding="utf-8")
    draw.text((left, top), text, textColor, font=fontText)
    return cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)


def get_split_merge(img):
    h,w,c = img.shape
    img_upper = img[0:int(5/12*h),:]
    img_lower = img[int(1/3*h):,:]
    img_upper = cv2.resize(img_upper,(img_lower.shape[1],img_lower.shape[0]))
    new_img = np.hstack((img_upper,img_lower))
    return new_img



class myNet_ocr(nn.Module):
    def __init__(self, cfg=None, num_classes=78, export=False):
        super(myNet_ocr, self).__init__()
        if cfg is None:
            cfg = [32, 32, 64, 64, 'M', 128, 128, 'M', 196, 196, 'M', 256, 256]
            # cfg =[32,32,'M',64,64,'M',128,128,'M',256,256]
        self.feature = self.make_layers(cfg, True)
        self.export = export
        # self.classifier = nn.Linear(cfg[-1], num_classes)
        # self.loc =  nn.MaxPool2d((2, 2), (5, 1), (0, 1),ceil_mode=True)
        # self.loc =  nn.AvgPool2d((2, 2), (5, 2), (0, 1),ceil_mode=False)
        self.loc = nn.MaxPool2d((5, 2), (1, 1), (0, 1), ceil_mode=False)
        self.newCnn = nn.Conv2d(cfg[-1], num_classes, 1, 1)
        # self.newBn=nn.BatchNorm2d(num_classes)

    def make_layers(self, cfg, batch_norm=False):
        layers = []
        in_channels = 3
        for i in range(len(cfg)):
            if i == 0:
                conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=5, stride=1)
                if batch_norm:
                    layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                else:
                    layers += [conv2d, nn.ReLU(inplace=True)]
                in_channels = cfg[i]
            else:
                if cfg[i] == 'M':
                    layers += [nn.MaxPool2d(kernel_size=3, stride=2, ceil_mode=True)]
                else:
                    conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=3, padding=(1, 1), stride=1)
                    if batch_norm:
                        layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                    else:
                        layers += [conv2d, nn.ReLU(inplace=True)]
                    in_channels = cfg[i]
        return nn.Sequential(*layers)

    def forward(self, x):
        x = self.feature(x)
        x = self.loc(x)
        x = self.newCnn(x)
        # x=self.newBn(x)
        if self.export:
            conv = x.squeeze(2)  # b *512 * width
            conv = conv.transpose(2, 1)  # [w, b, c]
            # conv =conv.argmax(dim=2)
            return conv
        else:
            b, c, h, w = x.size()
            assert h == 1, "the height of conv must be 1"
            conv = x.squeeze(2)  # b *512 * width
            conv = conv.permute(2, 0, 1)  # [w, b, c]
            # output = F.log_softmax(self.rnn(conv), dim=2)
            output = torch.softmax(conv, dim=2)
            return output


myCfg = [32, 'M', 64, 'M', 96, 'M', 128, 'M', 256]


class myNet(nn.Module):
    def __init__(self, cfg=None, num_classes=3):
        super(myNet, self).__init__()
        if cfg is None:
            cfg = myCfg
        self.feature = self.make_layers(cfg, True)
        self.classifier = nn.Linear(cfg[-1], num_classes)

    def make_layers(self, cfg, batch_norm=False):
        layers = []
        in_channels = 3
        for i in range(len(cfg)):
            if i == 0:
                conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=5, stride=1)
                if batch_norm:
                    layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                else:
                    layers += [conv2d, nn.ReLU(inplace=True)]
                in_channels = cfg[i]
            else:
                if cfg[i] == 'M':
                    layers += [nn.MaxPool2d(kernel_size=3, stride=2, ceil_mode=True)]
                else:
                    conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=3, padding=1, stride=1)
                    if batch_norm:
                        layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                    else:
                        layers += [conv2d, nn.ReLU(inplace=True)]
                    in_channels = cfg[i]
        return nn.Sequential(*layers)

    def forward(self, x):
        x = self.feature(x)
        x = nn.AvgPool2d(kernel_size=3, stride=1)(x)
        x = x.view(x.size(0), -1)
        y = self.classifier(x)
        return y


class MyNet_color(nn.Module):
    def __init__(self, class_num=6):
        super(MyNet_color, self).__init__()
        self.class_num = class_num
        self.backbone = nn.Sequential(
            nn.Conv2d(in_channels=3, out_channels=16, kernel_size=(5, 5), stride=(1, 1)),  # 0
            torch.nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(kernel_size=(2, 2)),
            nn.Dropout(0),
            nn.Flatten(),
            nn.Linear(480, 64),
            nn.Dropout(0),
            nn.ReLU(),
            nn.Linear(64, class_num),
            nn.Dropout(0),
            nn.Softmax(1)
        )

    def forward(self, x):
        logits = self.backbone(x)

        return logits


class myNet_ocr_color(nn.Module):
    def __init__(self, cfg=None, num_classes=78, export=False, color_num=None):
        super(myNet_ocr_color, self).__init__()
        if cfg is None:
            cfg = [32, 32, 64, 64, 'M', 128, 128, 'M', 196, 196, 'M', 256, 256]
            # cfg =[32,32,'M',64,64,'M',128,128,'M',256,256]
        self.feature = self.make_layers(cfg, True)
        self.export = export
        self.color_num = color_num
        self.conv_out_num = 12  # 颜色第一个卷积层输出通道12
        if self.color_num:
            self.conv1 = nn.Conv2d(cfg[-1], self.conv_out_num, kernel_size=3, stride=2)
            self.bn1 = nn.BatchNorm2d(self.conv_out_num)
            self.relu1 = nn.ReLU(inplace=True)
            self.gap = nn.AdaptiveAvgPool2d(output_size=1)
            self.color_classifier = nn.Conv2d(self.conv_out_num, self.color_num, kernel_size=1, stride=1)
            self.color_bn = nn.BatchNorm2d(self.color_num)
            self.flatten = nn.Flatten()
        self.loc = nn.MaxPool2d((5, 2), (1, 1), (0, 1), ceil_mode=False)
        self.newCnn = nn.Conv2d(cfg[-1], num_classes, 1, 1)
        # self.newBn=nn.BatchNorm2d(num_classes)

    def make_layers(self, cfg, batch_norm=False):
        layers = []
        in_channels = 3
        for i in range(len(cfg)):
            if i == 0:
                conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=5, stride=1)
                if batch_norm:
                    layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                else:
                    layers += [conv2d, nn.ReLU(inplace=True)]
                in_channels = cfg[i]
            else:
                if cfg[i] == 'M':
                    layers += [nn.MaxPool2d(kernel_size=3, stride=2, ceil_mode=True)]
                else:
                    conv2d = nn.Conv2d(in_channels, cfg[i], kernel_size=3, padding=(1, 1), stride=1)
                    if batch_norm:
                        layers += [conv2d, nn.BatchNorm2d(cfg[i]), nn.ReLU(inplace=True)]
                    else:
                        layers += [conv2d, nn.ReLU(inplace=True)]
                    in_channels = cfg[i]
        return nn.Sequential(*layers)

    def forward(self, x):
        x = self.feature(x)
        if self.color_num:
            x_color = self.conv1(x)
            x_color = self.bn1(x_color)
            x_color = self.relu1(x_color)
            x_color = self.color_classifier(x_color)
            x_color = self.color_bn(x_color)
            x_color = self.gap(x_color)
            x_color = self.flatten(x_color)
        x = self.loc(x)
        x = self.newCnn(x)

        if self.export:
            conv = x.squeeze(2)  # b *512 * width
            conv = conv.transpose(2, 1)  # [w, b, c]
            if self.color_num:
                return conv, x_color
            return conv
        # else:
        #     b, c, h, w = x.size()
        #     assert h == 1, "the height of conv must be 1"
        #     conv = x.squeeze(2)  # b *512 * width
        #     conv = conv.permute(2, 0, 1)  # [w, b, c]
        #     output = F.log_softmax(conv, dim=2)
        #     if self.color_num:
        #         return output, x_color
        #     return output


def cv_imread(path):  # 可以读取中文路径的图片
    img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), -1)
    return img


def allFilePath(rootPath, allFIleList):
    fileList = os.listdir(rootPath)
    for temp in fileList:
        if os.path.isfile(os.path.join(rootPath, temp)):
            if temp.endswith('.jpg') or temp.endswith('.png') or temp.endswith('.JPG'):
                allFIleList.append(os.path.join(rootPath, temp))
        else:
            allFilePath(os.path.join(rootPath, temp), allFIleList)


device = torch.device('cuda') if torch.cuda.is_available() else torch.device("cpu")
color = ['黑色', '蓝色', '绿色', '白色', '黄色']
plateName = r"#京沪津渝冀晋蒙辽吉黑苏浙皖闽赣鲁豫鄂湘粤桂琼川贵云藏陕甘青宁新学警港澳挂使领民航危0123456789ABCDEFGHJKLMNPQRSTUVWXYZ险品"
mean_value, std_value = (0.588, 0.193)


def decodePlate(preds):
    pre = 0
    newPreds = []
    index = []
    for i in range(len(preds)):
        if preds[i] != 0 and preds[i] != pre:
            newPreds.append(preds[i])
            index.append(i)
        pre = preds[i]
    return newPreds, index


def image_processing(img, device):
    img = cv2.resize(img, (168, 48))
    img = np.reshape(img, (48, 168, 3))

    # normalize
    img = img.astype(np.float32)
    img = (img / 255. - mean_value) / std_value
    img = img.transpose([2, 0, 1])
    img = torch.from_numpy(img)

    img = img.to(device)
    img = img.view(1, *img.size())
    return img


def get_plate_result(img, device, model, is_color=False):
    input = image_processing(img, device)
    if is_color:  # 是否识别颜色
        preds, color_preds = model(input)
        color_preds = torch.softmax(color_preds, dim=-1)
        color_conf, color_index = torch.max(color_preds, dim=-1)
        color_conf = color_conf.item()
    else:
        preds = model(input)
    preds = torch.softmax(preds, dim=-1)
    prob, index = preds.max(dim=-1)
    index = index.view(-1).detach().cpu().numpy()
    prob = prob.view(-1).detach().cpu().numpy()

    # preds=preds.view(-1).detach().cpu().numpy()
    newPreds, new_index = decodePlate(index)
    prob = prob[new_index]
    plate = ""
    for i in newPreds:
        plate += plateName[i]
    # if not (plate[0] in plateName[1:44] ):
    #     return ""
    if is_color:
        return plate, prob, color[color_index], color_conf  # 返回车牌号以及每个字符的概率,以及颜色，和颜色的概率
    else:
        return plate, prob


def init_model(device, model_path, is_color=False):
    # print( print(sys.path))
    # model_path ="plate_recognition/model/checkpoint_61_acc_0.9715.pth"
    check_point = torch.load(model_path, map_location=device)
    model_state = check_point['state_dict']
    cfg = check_point['cfg']
    color_classes = 0
    if is_color:
        color_classes = 5  # 颜色类别数
    model = myNet_ocr_color(num_classes=len(plateName), export=True, cfg=cfg, color_num=color_classes)

    model.load_state_dict(model_state, strict=False)
    model.to(device)
    model.eval()
    return model




def allFilePath(rootPath,allFIleList):# 读取文件夹内的文件，放到list
    fileList = os.listdir(rootPath)
    for temp in fileList:
        if os.path.isfile(os.path.join(rootPath,temp)):
            allFIleList.append(os.path.join(rootPath,temp))
        else:
            allFilePath(os.path.join(rootPath,temp),allFIleList)
            
def four_point_transform(image, pts):                       #透视变换得到车牌小图
    # rect = order_points(pts)
    rect = pts.astype('float32')
    (tl, tr, br, bl) = rect
    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))
    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    maxHeight = max(int(heightA), int(heightB))
    dst = np.array([
        [0, 0],
        [maxWidth - 1, 0],
        [maxWidth - 1, maxHeight - 1],
        [0, maxHeight - 1]], dtype = "float32")
    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
    return warped
            

def letter_box(img,size=(640,640)):  #yolo 前处理 letter_box操作
    h,w,_=img.shape
    r=min(size[0]/h,size[1]/w)
    new_h,new_w=int(h*r),int(w*r)
    new_img = cv2.resize(img,(new_w,new_h))
    left= int((size[1]-new_w)/2)
    top=int((size[0]-new_h)/2)   
    right = size[1]-left-new_w
    bottom=size[0]-top-new_h 
    img =cv2.copyMakeBorder(new_img,top,bottom,left,right,cv2.BORDER_CONSTANT,value=(114,114,114))
    return img,r,left,top

def load_model(weights, device):  #加载yolov8 模型
    model = attempt_load_weights(weights,device=device)  # load FP32 model
    return model    

def xywh2xyxy(det):     #xywh转化为xyxy
    y = det.clone()
    y[:,0]=det[:,0]-det[0:,2]/2
    y[:,1]=det[:,1]-det[0:,3]/2
    y[:,2]=det[:,0]+det[0:,2]/2
    y[:,3]=det[:,1]+det[0:,3]/2
    return y

def my_nums(dets,iou_thresh):  #nms操作
    y = dets.clone()
    y_box_score = y[:,:5]
    index = torch.argsort(y_box_score[:,-1],descending=True)
    keep = []
    while index.size()[0]>0:
        i = index[0].item()
        keep.append(i)
        x1=torch.maximum(y_box_score[i,0],y_box_score[index[1:],0])
        y1=torch.maximum(y_box_score[i,1],y_box_score[index[1:],1])
        x2=torch.minimum(y_box_score[i,2],y_box_score[index[1:],2])
        y2=torch.minimum(y_box_score[i,3],y_box_score[index[1:],3])
        zero_=torch.tensor(0).to(device)
        w=torch.maximum(zero_,x2-x1)
        h=torch.maximum(zero_,y2-y1)
        inter_area = w*h
        nuion_area1 =(y_box_score[i,2]-y_box_score[i,0])*(y_box_score[i,3]-y_box_score[i,1]) #计算交集
        union_area2 =(y_box_score[index[1:],2]-y_box_score[index[1:],0])*(y_box_score[index[1:],3]-y_box_score[index[1:],1])#计算并集

        iou = inter_area/(nuion_area1+union_area2-inter_area)#计算iou
        
        idx = torch.where(iou<=iou_thresh)[0]   #保留iou小于iou_thresh的
        index=index[idx+1]
    return keep


def restore_box(dets,r,left,top):  #坐标还原到原图上

    dets[:,[0,2]]=dets[:,[0,2]]-left
    dets[:,[1,3]]= dets[:,[1,3]]-top
    dets[:,:4]/=r
    # dets[:,5:13]/=r

    return dets
    # pass

def post_processing(prediction,conf,iou_thresh,r,left,top):  #后处理

    prediction = prediction.permute(0,2,1).squeeze(0)
    xc = prediction[:, 4:6].amax(1) > conf  #过滤掉小于conf的框         
    x = prediction[xc]
    if not len(x):
        return []
    boxes = x[:,:4]  #框
    boxes = xywh2xyxy(boxes)  #中心点 宽高 变为 左上 右下两个点
    score,index = torch.max(x[:,4:6],dim=-1,keepdim=True) #找出得分和所属类别
    x = torch.cat((boxes,score,x[:,6:14],index),dim=1)      #重新组合
    
    score = x[:,4]
    keep =my_nums(x,iou_thresh)
    x=x[keep]
    x=restore_box(x,r,left,top)
    return x

def pre_processing(img,opt,device):  #前处理
    img, r,left,top= letter_box(img,(opt.img_size,opt.img_size))
    # print(img.shape)
    img=img[:,:,::-1].transpose((2,0,1)).copy()  #bgr2rgb hwc2chw
    img = torch.from_numpy(img).to(device)
    img = img.float()
    img = img/255.0
    img =img.unsqueeze(0)
    return img ,r,left,top

def det_rec_plate(img, img_ori, detect_model, plate_rec_model, use_tracking=False, track_id=None):
    result_list=[]
    img,r,left,top = pre_processing(img,opt,device)  #前处理
    
    # 根据是否使用跟踪功能选择不同的处理方式
    if use_tracking and isinstance(detect_model, YOLO):
        # 使用跟踪功能时，直接使用原始图像进行推理
        results = detect_model.track(img_ori, persist=True, verbose=False)
        if results[0].boxes is not None and len(results[0].boxes) > 0:
            boxes = results[0].boxes.cpu().numpy()
            for i, box in enumerate(boxes):
                result_dict = {}
                # 获取边界框坐标
                rect = box.xyxy[0].astype(int).tolist()
                
                # 添加边界检查
                if rect[0] >= img_ori.shape[1] or rect[2] <= 0 or rect[1] >= img_ori.shape[0] or rect[3] <= 0:
                    continue
                
                # 确保坐标在有效范围内
                rect[0] = max(0, rect[0])
                rect[1] = max(0, rect[1])
                rect[2] = min(img_ori.shape[1], rect[2])
                rect[3] = min(img_ori.shape[0], rect[3])
                
                # 检查ROI区域是否有效
                if rect[2] <= rect[0] or rect[3] <= rect[1]:
                    continue
                    
                # 获取类别和置信度
                label = int(box.cls[0])
                conf = box.conf[0]
                
                # 获取跟踪ID（如果有）
                track_id = None
                if hasattr(box, 'id') and box.id is not None:
                    track_id = int(box.id[0])
                
                # 提取车牌ROI
                roi_img = img_ori[rect[1]:rect[3], rect[0]:rect[2]]
                
                # 检查ROI是否为空
                if roi_img is None or roi_img.size == 0:
                    continue
                    
                if int(label):
                    roi_img = get_split_merge(roi_img)
                
                # 识别车牌
                plate_number, rec_prob, plate_color, color_conf = get_plate_result(roi_img, device, plate_rec_model, is_color=True)
                
                # 构建结果字典
                result_dict['plate_no'] = plate_number   # 车牌号
                result_dict['plate_color'] = plate_color   # 车牌颜色
                result_dict['rect'] = rect                      # 车牌roi区域
                result_dict['detect_conf'] = float(conf)              # 检测区域得分
                result_dict['roi_height'] = roi_img.shape[0]  # 车牌高度
                result_dict['color_conf'] = color_conf    # 颜色得分
                result_dict['plate_type'] = int(label)   # 单双层 0单层 1双层
                if track_id is not None:
                    result_dict['track_id'] = track_id   # 跟踪ID
                result_list.append(result_dict)
    else:
        # 使用原始检测方式
        predict = detect_model(img)[0]                   
        outputs = post_processing(predict, 0.3, 0.5, r, left, top) # 后处理
        for output in outputs:
            result_dict = {}
            output = output.squeeze().cpu().numpy().tolist()
            rect = output[:4]
            rect = [int(x) for x in rect]
            
            # 添加边界检查
            if rect[0] >= img_ori.shape[1] or rect[2] <= 0 or rect[1] >= img_ori.shape[0] or rect[3] <= 0:
                continue
            
            # 确保坐标在有效范围内
            rect[0] = max(0, rect[0])
            rect[1] = max(0, rect[1])
            rect[2] = min(img_ori.shape[1], rect[2])
            rect[3] = min(img_ori.shape[0], rect[3])
            
            # 检查ROI区域是否有效
            if rect[2] <= rect[0] or rect[3] <= rect[1]:
                continue
                
            label = output[-1]
            roi_img = img_ori[rect[1]:rect[3], rect[0]:rect[2]]
            
            # 检查ROI是否为空
            if roi_img is None or roi_img.size == 0:
                continue
                
            if int(label):
                roi_img = get_split_merge(roi_img)
            
            # 识别车牌
            plate_number, rec_prob, plate_color, color_conf = get_plate_result(roi_img, device, plate_rec_model, is_color=True)
            
            # 构建结果字典
            result_dict['plate_no'] = plate_number   # 车牌号
            result_dict['plate_color'] = plate_color   # 车牌颜色
            result_dict['rect'] = rect                      # 车牌roi区域
            result_dict['detect_conf'] = output[4]              # 检测区域得分
            result_dict['roi_height'] = roi_img.shape[0]  # 车牌高度
            result_dict['color_conf'] = color_conf    # 颜色得分
            result_dict['plate_type'] = int(label)   # 单双层 0单层 1双层
            if track_id is not None:
                result_dict['track_id'] = track_id   # 跟踪ID
            result_list.append(result_dict)
    
    return result_list


def draw_result(orgimg,dict_list,is_color=False):   # 车牌结果画出来
    result_str =""
    for result in dict_list:
        rect_area = result['rect']
        
        x,y,w,h = rect_area[0],rect_area[1],rect_area[2]-rect_area[0],rect_area[3]-rect_area[1]
        padding_w = 0.05*w
        padding_h = 0.11*h
        rect_area[0]=max(0,int(x-padding_w))
        rect_area[1]=max(0,int(y-padding_h))
        rect_area[2]=min(orgimg.shape[1],int(rect_area[2]+padding_w))
        rect_area[3]=min(orgimg.shape[0],int(rect_area[3]+padding_h))

        height_area = result['roi_height']
        # landmarks=result['landmarks']
        result_p = result['plate_no']
        if result['plate_type']==0:#单层
            result_p+=" "+result['plate_color']
        else:                             #双层
            result_p+=" "+result['plate_color']+"双层"
            
        # 如果有跟踪ID，添加到显示文本中
        if 'track_id' in result:
            result_p += f" ID:{result['track_id']}"
            
        result_str+=result_p+" "
        # for i in range(4):  #关键点
        #     cv2.circle(orgimg, (int(landmarks[i][0]), int(landmarks[i][1])), 5, clors[i], -1)
        
        # 根据是否有跟踪ID选择不同的颜色
        box_color = (0, 255, 0) if 'track_id' in result else (0, 0, 255)  # 有跟踪ID用绿色，否则用红色
        cv2.rectangle(orgimg,(rect_area[0],rect_area[1]),(rect_area[2],rect_area[3]),box_color,2) #画框
        
        labelSize = cv2.getTextSize(result_p,cv2.FONT_HERSHEY_SIMPLEX,0.5,1) #获得字体的大小
        if rect_area[0]+labelSize[0][0]>orgimg.shape[1]:                 #防止显示的文字越界
            rect_area[0]=int(orgimg.shape[1]-labelSize[0][0])
        orgimg=cv2.rectangle(orgimg,(rect_area[0],int(rect_area[1]-round(1.6*labelSize[0][1]))),(int(rect_area[0]+round(1.2*labelSize[0][0])),rect_area[1]+labelSize[1]),(255,255,255),cv2.FILLED)#画文字框,背景白色
        
        if len(result)>=6:
            orgimg=cv2ImgAddText(orgimg,result_p,rect_area[0],int(rect_area[1]-round(1.6*labelSize[0][1])),(0,0,0),21)
            # orgimg=cv2ImgAddText(orgimg,result_p,rect_area[0]-height_area,rect_area[1]-height_area-10,(0,255,0),height_area)
               
    # print(result_str)
    return orgimg


def process_video(video_path, detect_model, plate_rec_model, save_path, opt):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("Error: Could not open video.")
        return

    frame_count = 0
    time_all = 0
    use_tracking = isinstance(detect_model, YOLO)
    
    # 创建字典来跟踪每个ID出现的次数
    id_counter = {}

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        time_b = time.time()
        img_ori = copy.deepcopy(frame)
        result_list = det_rec_plate(frame, img_ori, detect_model, plate_rec_model, use_tracking=use_tracking)

        # 初始化打印用的变量，避免未赋值错误
        plate3 = "未识别"
        id3 = "无"

        # 处理检测结果，跟踪ID出现次数
        for result in result_list:
            if 'track_id' in result and 'plate_no' in result:
                track_id = result['track_id']
                plate_no = result['plate_no']
                
                # 更新ID计数
                if track_id not in id_counter:
                    id_counter[track_id] = 1
                else:
                    id_counter[track_id] += 1
                
                # 当ID第三次出现时打印信息
                if id_counter[track_id] == 3:
                    plate3 = plate_no
                    id3 = track_id
                    # print(f"车牌号: {plate_no}, ID: {track_id}")
        
        processed_frame = draw_result(frame, result_list)
        time_e = time.time()
        time_gap = time_e - time_b
        time_all += time_gap

        if plate3 != "未识别":
            print(f"车牌号: {plate3}, ID: {id3}")

        # 显示处理后的帧，不保存视频
        cv2.imshow("Processed Video", processed_frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        if frame_count % 30 == 0:
            print(f"Processed {frame_count} frames, average time per frame: {time_all / frame_count:.3f}s")

    cap.release()
    cv2.destroyAllWindows()
    print("Video processing completed.")
    print(f"Total frames: {frame_count}, Average time per frame: {time_all / frame_count:.3f}s")


if __name__ == "__main__":
    # 使用配置类替代argparse
    class Config:
        def __init__(self):
            self.detect_model = r'weights/yolov8s.pt'  # yolov8检测模型
            self.rec_model = r'weights/plate_rec_color.pth'  # 车牌字符识别模型
            self.image_path = ''  # 待识别图片路径
            self.video_path = 'imgs/VCG4289598877.mp4'  # 视频路径参数
            self.img_size = 640  # yolov8 网络模型输入大小
            self.output = 'result'  # 结果保存的文件夹
            self.tracking = True  # 跟踪功能开关
            self.tracker = 'botsort.yaml'  # 跟踪器类型
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    clors = [(255,0,0),(0,255,0),(0,0,255),(255,255,0),(0,255,255)]
    opt = Config()
    save_path = opt.output                

    if not os.path.exists(save_path): 
        os.mkdir(save_path)
    
    # 根据是否启用跟踪功能选择不同的模型加载方式
    if opt.tracking:
        # 使用YOLO类加载模型，支持跟踪功能
        print(f"Loading YOLO model with tracking enabled, using {opt.tracker} tracker...")
        detect_model = YOLO(opt.detect_model)
        detect_model.to(device)
    else:
        # 使用原始方式加载模型，不支持跟踪
        detect_model = load_model(opt.detect_model, device)
        
    plate_rec_model = init_model(device, opt.rec_model, is_color=True)
    
    # 计算模型参数量
    if not opt.tracking:
        total = sum(p.numel() for p in detect_model.parameters())
        print(f"yolov8 detect params: {total/1e6:.2f}M")
    total_1 = sum(p.numel() for p in plate_rec_model.parameters())
    print(f"rec params: {total_1/1e6:.2f}M")
    
    if not opt.tracking:
        detect_model.eval()

    # 根据输入类型选择处理方式
    if opt.video_path and os.path.isfile(opt.video_path):
        # 处理视频
        process_video(opt.video_path, detect_model, plate_rec_model, save_path, opt)
    else:
        # 处理图片
        file_list = []
        allFilePath(opt.image_path, file_list)
        count = 0
        time_all = 0
        time_begin = time.time()
        for pic_ in file_list:
            if not pic_.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):  # 跳过非图片文件
                continue
            print(count, pic_, end=" ")
            time_b = time.time()
            img = cv2.imread(pic_)
            img_ori = copy.deepcopy(img)
            result_list = det_rec_plate(img, img_ori, detect_model, plate_rec_model)
            time_e = time.time()
            ori_img = draw_result(img, result_list)
            img_name = os.path.basename(pic_)
            save_img_path = os.path.join(save_path, img_name)
            time_gap = time_e - time_b
            if count:
                time_all += time_gap
            count += 1
            cv2.imwrite(save_img_path, ori_img)
        if count > 1:
            print(f"sumTime time is {time.time()-time_begin} s, average pic time is {time_all/(count-1)}")
     