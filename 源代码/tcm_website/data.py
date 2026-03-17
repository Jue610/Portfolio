# data.py - 完整修改版（文章无图片）
import os
import csv
import json
from datetime import datetime
from app import app, db, User, Medicine, Acupoint, Article, HealthCheckin, Favorite, ConstitutionQuestion, \
    ConstitutionOption, UserConstitutionResult
from werkzeug.security import generate_password_hash


def create_directories():
    """创建必要的目录结构"""
    directories = [
        'static/images/medicines',
        'static/images/acupoints',
        'static/images/articles'
    ]

    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✓ 创建目录: {directory}")


def import_medicines():
    """导入中药数据"""
    print("\n开始导入中药数据...")

    # 中药数据示例
    medicines_data = [
        {
            "name": "人参",
            "pinyin": "Renshen",
            "alias": "山参、园参、神草",
            "category": "补虚药",
            "taste": "甘、微苦，平",
            "meridian_tropism": "脾、肺、心经",
            "efficacy": "大补元气，复脉固脱，补脾益肺，生津养血，安神益智。用于体虚欲脱，肢冷脉微，脾虚食少，肺虚喘咳，津伤口渴，内热消渴，气血亏虚，久病虚羸，惊悸失眠，阳痿宫冷。",
            "usage_dosage": "3-9g，另煎兑服；也可研粉吞服，一次2g，一日2次。\n不宜与藜芦、五灵脂同用。",
            "contraindications": "实证、热证忌服。不宜与藜芦、五灵脂同用。",
            "modern_research": "人参主要含有人参皂苷、人参多糖、挥发油、氨基酸、微量元素等成分。现代研究表明人参具有增强免疫力、抗疲劳、抗衰老、调节中枢神经系统、改善心血管功能、促进造血功能等作用。",
            "image_url": "/static/images/medicines/renshen.jpg"
        },
        {
            "name": "枸杞子",
            "pinyin": "Gouqizi",
            "alias": "枸杞果、杞子、红耳坠",
            "category": "补虚药",
            "taste": "甘，平",
            "meridian_tropism": "肝、肾经",
            "efficacy": "滋补肝肾，益精明目。用于虚劳精亏，腰膝酸痛，眩晕耳鸣，阳痿遗精，内热消渴，血虚萎黄，目昏不明。",
            "usage_dosage": "6-12g，煎服或泡茶饮。",
            "contraindications": "外感实热、脾虚有湿及泄泻者忌服。",
            "modern_research": "枸杞子含有枸杞多糖、甜菜碱、胡萝卜素、维生素C、钙、磷、铁等。具有增强免疫力、抗衰老、抗肿瘤、保肝、降血糖、降血脂等作用。",
            "image_url": "/static/images/medicines/gouqizi.jpg"
        },
        {
            "name": "当归",
            "pinyin": "Danggui",
            "alias": "秦归、云归、西当归",
            "category": "补血药",
            "taste": "甘、辛，温",
            "meridian_tropism": "肝、心、脾经",
            "efficacy": "补血活血，调经止痛，润肠通便。用于血虚萎黄，眩晕心悸，月经不调，经闭痛经，虚寒腹痛，风湿痹痛，跌扑损伤，痈疽疮疡，肠燥便秘。",
            "usage_dosage": "6-12g，煎服。",
            "contraindications": "湿盛中满、大便溏泄者慎用。",
            "modern_research": "当归含有挥发油、阿魏酸、当归多糖、维生素B12等成分。具有促进造血、抗血栓、抗心律失常、降血脂、抗炎、镇痛、保肝等作用。",
            "image_url": "/static/images/medicines/danggui.jpg"
        },
        {
            "name": "黄芪",
            "pinyin": "Huangqi",
            "alias": "黄耆、绵芪、北芪",
            "category": "补虚药",
            "taste": "甘，微温",
            "meridian_tropism": "脾、肺经",
            "efficacy": "补气升阳，固表止汗，利水消肿，生津养血，行滞通痹，托毒排脓，敛疮生肌。用于气虚乏力，食少便溏，中气下陷，久泻脱肛，便血崩漏，表虚自汗，气虚水肿，内热消渴，血虚萎黄，半身不遂，痹痛麻木，痈疽难溃，久溃不敛。",
            "usage_dosage": "9-30g，煎服。",
            "contraindications": "表实邪盛、气滞湿阻、食积内停、阴虚阳亢、痈疽初起或溃后热毒尚盛者均不宜用。",
            "modern_research": "黄芪主要含黄芪多糖、黄芪皂苷、黄酮类化合物等。具有增强免疫力、抗疲劳、抗衰老、保肝、利尿、降血压、降血糖等作用。",
            "image_url": "/static/images/medicines/huangqi.jpg"
        },
        {
            "name": "甘草",
            "pinyin": "Gancao",
            "alias": "国老、甜草、蜜草",
            "category": "补虚药",
            "taste": "甘，平",
            "meridian_tropism": "心、肺、脾、胃经",
            "efficacy": "补脾益气，清热解毒，祛痰止咳，缓急止痛，调和诸药。用于脾胃虚弱，倦怠乏力，心悸气短，咳嗽痰多，脘腹、四肢挛急疼痛，痈肿疮毒，缓解药物毒性、烈性。",
            "usage_dosage": "2-10g，煎服。",
            "contraindications": "不宜与海藻、京大戟、红大戟、甘遂、芫花同用。湿盛胀满、浮肿者不宜用。",
            "modern_research": "甘草含有甘草酸、甘草次酸、甘草黄酮等成分。具有抗炎、抗过敏、抗溃疡、保肝、解毒、镇咳祛痰、调节免疫功能等作用。",
            "image_url": "/static/images/medicines/gancao.jpg"
        },
        {
            "name": "金银花",
            "pinyin": "Jinyinhua",
            "alias": "忍冬花、双花、二花",
            "category": "清热药",
            "taste": "甘，寒",
            "meridian_tropism": "肺、心、胃经",
            "efficacy": "清热解毒，疏散风热。用于痈肿疔疮，喉痹，丹毒，热毒血痢，风热感冒，温病发热。",
            "usage_dosage": "6-15g，煎服。",
            "contraindications": "脾胃虚寒及气虚疮疡脓清者忌用。",
            "modern_research": "金银花含有绿原酸、异绿原酸、黄酮类化合物等。具有抗菌、抗病毒、抗炎、解热、保肝、降血脂、增强免疫力等作用。",
            "image_url": "/static/images/medicines/jinyinhua.jpg"
        },
        {
            "name": "菊花",
            "pinyin": "Juhua",
            "alias": "杭菊、滁菊、贡菊",
            "category": "清热药",
            "taste": "甘、苦，微寒",
            "meridian_tropism": "肺、肝经",
            "efficacy": "散风清热，平肝明目，清热解毒。用于风热感冒，头痛眩晕，目赤肿痛，眼目昏花，疮痈肿毒。",
            "usage_dosage": "5-10g，煎服或泡茶饮。",
            "contraindications": "气虚胃寒、食少泄泻者慎用。",
            "modern_research": "菊花含有挥发油、黄酮类、氨基酸等成分。具有抗菌、抗病毒、抗炎、降压、扩张冠状动脉、增强毛细血管抵抗力等作用。",
            "image_url": "/static/images/medicines/juhua.jpg"
        },
        {
            "name": "三七",
            "pinyin": "Sanqi",
            "alias": "田七、金不换、参三七",
            "category": "止血药",
            "taste": "甘、微苦，温",
            "meridian_tropism": "肝、胃经",
            "efficacy": "散瘀止血，消肿定痛。用于咯血，吐血，衄血，便血，崩漏，外伤出血，胸腹刺痛，跌扑肿痛。",
            "usage_dosage": "3-9g，研末吞服，一次1-3g；外用适量。",
            "contraindications": "孕妇慎用。血虚无瘀者忌用。",
            "modern_research": "三七含有三七皂苷、黄酮类、多糖等成分。具有止血、抗血栓、促进造血、扩张血管、降压、抗炎、镇痛、保肝、抗肿瘤等作用。",
            "image_url": "/static/images/medicines/sanqi.jpg"
        },
        {
            "name": "茯苓",
            "pinyin": "Fuling",
            "alias": "云苓、茯菟、松苓",
            "category": "利水渗湿药",
            "taste": "甘、淡，平",
            "meridian_tropism": "心、肺、脾、肾经",
            "efficacy": "利水渗湿，健脾宁心。用于水肿尿少，痰饮眩悸，脾虚食少，便溏泄泻，心神不安，惊悸失眠。",
            "usage_dosage": "10-15g，煎服。",
            "contraindications": "虚寒精滑或气虚下陷者忌服。",
            "modern_research": "茯苓含有茯苓多糖、茯苓酸、蛋白质等成分。具有利尿、镇静、增强免疫力、抗肿瘤、保肝、降血糖等作用。",
            "image_url": "/static/images/medicines/fuling.jpg"
        },
        {
            "name": "陈皮",
            "pinyin": "Chenpi",
            "alias": "橘皮、广陈皮",
            "category": "理气药",
            "taste": "苦、辛，温",
            "meridian_tropism": "肺、脾经",
            "efficacy": "理气健脾，燥湿化痰。用于脘腹胀满，食少吐泻，咳嗽痰多。",
            "usage_dosage": "3-10g，煎服。",
            "contraindications": "气虚、阴虚燥咳者不宜用。吐血证慎用。",
            "modern_research": "陈皮含有挥发油、黄酮类化合物、维生素等成分。具有促进消化液分泌、排除肠内积气、抗炎、祛痰、平喘等作用。",
            "image_url": "/static/images/medicines/chenpi.jpg"
        }
    ]

    # 清空现有数据
    Medicine.query.delete()

    # 导入新数据
    count = 0
    for data in medicines_data:
        medicine = Medicine(**data)
        db.session.add(medicine)
        count += 1

    db.session.commit()
    print(f"✓ 成功导入 {count} 条中药数据")


def import_acupoints():
    """导入穴位数据"""
    print("\n开始导入穴位数据...")

    # 穴位数据示例
    acupoints_data = [
        {
            "name": "足三里",
            "pinyin": "Zusanli",
            "code": "ST36",
            "location": "小腿外侧，犊鼻下3寸，胫骨前嵴外1横指处。\n取穴方法：坐位屈膝，取犊鼻穴（外膝眼），向下量4横指（即3寸），胫骨前缘外1横指处。",
            "indications": "胃痛、呕吐、腹胀、肠鸣、消化不良、泄泻、便秘、痢疾、虚劳羸瘦、下肢痿痹、脚气、水肿、失眠、头晕、心悸、气短、乳痈、膝痛。\n保健作用：强壮要穴，调理脾胃，补中益气，通经活络，扶正祛邪。",
            "manipulation": "直刺1-2寸。\n艾灸：可用艾条温和灸10-15分钟，或艾炷灸5-7壮。\n按摩：用拇指指腹按揉，每次3-5分钟，每日2-3次。",
            "precautions": "孕妇慎针。\n针刺不宜过深，以免损伤神经血管。",
            "image_url": "/static/images/acupoints/zusanli.jpg"
        },
        {
            "name": "合谷",
            "pinyin": "Hegu",
            "code": "LI4",
            "location": "手背，第1、2掌骨间，当第二掌骨桡侧的中点处。\n取穴方法：以一手的拇指指骨关节横纹，放在另一手拇、食指之间的指蹼缘上，当拇指尖下是穴。",
            "indications": "头痛、目赤肿痛、鼻衄、齿痛、口眼歪斜、耳聋、咽喉肿痛、发热、无汗、多汗、腹痛、便秘、经闭、滞产、臂痛、手指挛痛。\n保健作用：镇痛要穴，清热解表，通经活络。",
            "manipulation": "直刺0.5-1寸。\n孕妇不宜针。\n按摩：用拇指按压，每次3-5分钟。",
            "precautions": "孕妇禁针。\n针刺时注意避开桡动脉。",
            "image_url": "/static/images/acupoints/hegu.jpg"
        },
        {
            "name": "关元",
            "pinyin": "Guanyuan",
            "code": "CV4",
            "location": "下腹部，前正中线上，脐中下3寸。\n取穴方法：仰卧位，肚脐正中直下4横指（3寸）处。",
            "indications": "中风脱证、虚劳冷惫、羸瘦无力、少腹疼痛、腹泻、痢疾、脱肛、遗精、阳痿、早泄、月经不调、痛经、闭经、崩漏、带下、不孕、小便频数、尿闭、疝气。\n保健作用：培元固本，补益下焦。",
            "manipulation": "直刺0.5-1寸。\n艾灸：常用保健要穴，可艾炷灸或温针灸。\n按摩：用手掌按摩，以发热为度。",
            "precautions": "孕妇慎用。\n膀胱充盈时不宜深刺。",
            "image_url": "/static/images/acupoints/guanyuan.jpg"
        },
        {
            "name": "中脘",
            "pinyin": "Zhongwan",
            "code": "CV12",
            "location": "上腹部，前正中线上，脐中上4寸。\n取穴方法：仰卧位，胸骨下端和肚脐连线中点处。",
            "indications": "胃痛、腹胀、呕吐、呃逆、吞酸、纳呆、食不化、疳积、黄疸、肠鸣、泄泻、便秘、便血、虚劳吐血、哮喘、头痛、失眠、惊悸、癫痫。",
            "manipulation": "直刺0.5-1寸。\n艾灸：可用艾条温和灸10-15分钟。\n按摩：用手掌顺时针按摩5-10分钟。",
            "precautions": "饭后不宜立即针灸。\n孕妇慎用。",
            "image_url": "/static/images/acupoints/zhongwan.jpg"
        },
        {
            "name": "气海",
            "pinyin": "Qihai",
            "code": "CV6",
            "location": "下腹部，前正中线上，脐中下1.5寸。\n取穴方法：仰卧位，肚脐正中直下2横指（1.5寸）处。",
            "indications": "绕脐腹痛、水肿鼓胀、脘腹胀满、水谷不化、大便不通、泄痢不禁、遗尿、遗精、阳痿、疝气、月经不调、痛经、经闭、崩漏、带下、不孕、产后恶露不止、胞衣不下、脏气虚惫、形体羸瘦、四肢乏力。",
            "manipulation": "直刺0.5-1寸。\n艾灸：常用保健要穴，可温针灸或艾炷灸。",
            "precautions": "孕妇慎用。\n膀胱充盈时不宜深刺。",
            "image_url": "/static/images/acupoints/qihai.jpg"
        },
        {
            "name": "三阴交",
            "pinyin": "Sanyinjiao",
            "code": "SP6",
            "location": "小腿内侧，足内踝尖上3寸，胫骨内侧缘后方。\n取穴方法：正坐或仰卧，内踝尖直上4横指（3寸），胫骨内侧面后缘。",
            "indications": "肠鸣腹胀、泄泻、月经不调、带下、阴挺、不孕、滞产、遗精、阳痿、遗尿、疝气、失眠、下肢痿痹、脚气。\n保健作用：妇科要穴，健脾和胃，调补肝肾。",
            "manipulation": "直刺1-1.5寸。\n孕妇禁针。\n按摩：用拇指按揉，每次3-5分钟。",
            "precautions": "孕妇禁针。\n针刺不宜过深。",
            "image_url": "/static/images/acupoints/sanyinjiao.jpg"
        },
        {
            "name": "太冲",
            "pinyin": "Taichong",
            "code": "LR3",
            "location": "足背，第1、2跖骨结合部之前凹陷中。\n取穴方法：在足背，第1、2趾间，趾蹼缘后方赤白肉际处，向上推至两骨结合部前凹陷中。",
            "indications": "头痛、眩晕、目赤肿痛、口眼歪斜、耳鸣、耳聋、咽喉肿痛、胁痛、腹胀、呃逆、黄疸、月经不调、痛经、经闭、带下、遗尿、小儿惊风、癫狂、癫痫、下肢痿痹、足跗肿痛。",
            "manipulation": "直刺0.5-0.8寸。\n按摩：用拇指按压，每次3-5分钟。",
            "precautions": "针刺时注意避开足背动脉。",
            "image_url": "/static/images/acupoints/taichong.jpg"
        },
        {
            "name": "内关",
            "pinyin": "Neiguan",
            "code": "PC6",
            "location": "前臂掌侧，腕横纹上2寸，掌长肌腱与桡侧腕屈肌腱之间。\n取穴方法：伸臂仰掌，腕横纹中点直上2横指（2寸），两筋之间。",
            "indications": "心痛、心悸、胸闷、胸痛、胃痛、呕吐、呃逆、失眠、癫狂、癫痫、郁证、眩晕、中风、偏瘫、肘臂挛痛、热病。\n保健作用：宽胸理气，宁心安神，和胃降逆。",
            "manipulation": "直刺0.5-1寸。\n按摩：用拇指按揉，每次3-5分钟。",
            "precautions": "针刺不宜过深，以免损伤正中神经。",
            "image_url": "/static/images/acupoints/neiguan.jpg"
        },
        {
            "name": "涌泉",
            "pinyin": "Yongquan",
            "code": "KI1",
            "location": "足底，蜷足时足前部凹陷处，约当足底第2、3跖趾缝纹头端与足跟连线的前1/3与后2/3交点上。\n取穴方法：仰卧或俯卧位，卷足时足前部凹陷处。",
            "indications": "头顶痛、头晕、眼花、咽喉痛、舌干、失音、小便不利、大便难、小儿惊风、足心热、癫疾、霍乱转筋、昏厥。\n保健作用：滋阴降火，宁心安神。",
            "manipulation": "直刺0.5-1寸。\n按摩：用拇指按压或手掌擦热，每次5-10分钟。",
            "precautions": "针刺时注意消毒，防止感染。",
            "image_url": "/static/images/acupoints/yongquan.jpg"
        },
        {
            "name": "百会",
            "pinyin": "Baihui",
            "code": "GV20",
            "location": "头部，前发际正中直上5寸，或两耳尖连线的中点处。\n取穴方法：正坐，两耳尖直上连线中点，或前发际正中直上5寸。",
            "indications": "头痛、眩晕、惊悸、健忘、失眠、癫狂、癫痫、中风不语、耳鸣、脱肛、痔疾、阴挺、久泻。\n保健作用：升阳举陷，醒脑开窍。",
            "manipulation": "平刺0.5-0.8寸。\n艾灸：可用艾条温和灸5-10分钟。\n按摩：用指腹按揉，每次3-5分钟。",
            "precautions": "小儿囟门未闭者禁针。",
            "image_url": "/static/images/acupoints/baihui.jpg"
        }
    ]

    # 清空现有数据
    Acupoint.query.delete()

    # 导入新数据
    count = 0
    for data in acupoints_data:
        acupoint = Acupoint(**data)
        db.session.add(acupoint)
        count += 1

    db.session.commit()
    print(f"✓ 成功导入 {count} 条穴位数据")


def import_articles():
    """导入文章数据（无图片）"""
    print("\n开始导入文章数据...")

    # 文章数据示例（无 image_url 字段）
    articles_data = [
        {
            "title": "春季养肝正当时：中医养生智慧",
            "content": """春季是万物复苏的季节，中医认为春季对应肝脏，此时养肝最为适宜。肝主疏泄，喜条达而恶抑郁，春季阳气升发，正是调养肝脏的好时机。

一、春季养肝的重要性
在中医理论中，五脏与四季相应，肝属木，与春季相应。春季是肝气最旺盛的季节，也是肝病容易复发的季节。因此，春季养肝对于维护身体健康至关重要。

二、春季养肝的方法
1. 饮食调理
   - 多食绿色蔬菜：如菠菜、芹菜、西兰花等
   - 适量食用酸味食物：如山楂、柠檬、醋等
   - 多喝水：促进新陈代谢，帮助肝脏排毒
   - 少吃油腻、辛辣食物：减轻肝脏负担

2. 起居调养
   - 早睡早起：顺应自然规律
   - 适当运动：如散步、太极拳、八段锦等
   - 保持心情舒畅：避免情绪波动过大

3. 穴位保健
   - 太冲穴：足背第一、二跖骨结合部前凹陷处
   - 肝俞穴：背部第九胸椎棘突下旁开1.5寸
   - 期门穴：乳头直下第六肋间隙

三、春季养生食谱推荐
1. 枸杞菊花茶
   - 原料：枸杞10克，菊花5克
   - 做法：开水冲泡，代茶饮
   - 功效：清肝明目，滋阴补肾

2. 菠菜猪肝汤
   - 原料：菠菜200克，猪肝100克
   - 做法：煮汤食用
   - 功效：补血养肝，明目润燥

四、注意事项
春季养肝虽好，但也要因人而异。如有肝病病史者，应在医生指导下进行调理。同时，春季也是过敏高发季节，过敏体质者需注意防护。

结语
春季养肝，顺应天时。让我们从饮食、起居、情志等方面全面调养，迎接一个健康活力的春天。""",
            "author": "张仲景",
            "category": "seasonal",
            "season": "spring",
            "tags": "春季,养肝,养生,中医,饮食调理",
            "view_count": 1250
        },
        {
            "title": "中医如何调理亚健康状态",
            "content": """现代人生活节奏快，压力大，常常处于亚健康状态。中医通过辨证论治，可以有效调理亚健康，恢复身体平衡。

一、什么是亚健康
亚健康是指介于健康与疾病之间的中间状态，主要表现为：
- 疲劳乏力，精神不振
- 失眠多梦，记忆力减退
- 情绪低落，易怒易躁
- 消化不良，食欲不振
- 免疫力下降，容易感冒

二、中医对亚健康的认识
中医认为亚健康主要是由于：
1. 阴阳失衡
2. 气血不足
3. 脏腑功能失调
4. 情志不畅
5. 饮食不节

三、中医调理方法
1. 中药调理
   - 气虚：人参、黄芪、白术
   - 血虚：当归、熟地、阿胶
   - 阴虚：麦冬、沙参、枸杞
   - 阳虚：肉桂、附子、干姜

2. 针灸治疗
   - 足三里：补益气血
   - 关元穴：温阳固本
   - 内关穴：宁心安神
   - 三阴交：调理三阴

3. 推拿按摩
   - 头部按摩：缓解头痛、失眠
   - 背部推拿：疏通经络
   - 足底按摩：调理全身

4. 饮食调理
   - 均衡营养，定时定量
   - 多吃五谷杂粮
   - 适量食用药膳

5. 运动养生
   - 太极拳：调和阴阳
   - 八段锦：舒展筋骨
   - 散步：促进气血循环

四、中医养生建议
1. 顺应四时：根据季节变化调整作息
2. 调畅情志：保持心情愉悦
3. 合理饮食：均衡营养，定时定量
4. 适当运动：增强体质
5. 充足睡眠：保证7-8小时睡眠

五、典型案例分析
王先生，35岁，程序员，长期加班，出现：
- 疲劳乏力，工作效率下降
- 失眠多梦，记忆力减退
- 食欲不振，消化不良

中医诊断：心脾两虚
治疗方案：
1. 中药：归脾汤加减
2. 针灸：足三里、三阴交、神门
3. 饮食：山药粥、红枣汤
4. 作息：保证充足睡眠

经过一个月调理，症状明显改善。

结语
亚健康不是病，但需要及时调理。中医通过整体观念和辨证论治，可以有效改善亚健康状态，提高生活质量。""",
            "author": "李时珍",
            "category": "expert",
            "season": None,
            "tags": "亚健康,调理,中医,养生,针灸",
            "view_count": 890
        },
        {
            "title": "秋季润燥食疗方：滋阴润肺食谱推荐",
            "content": """秋季干燥，易伤肺阴。中医认为肺喜润恶燥，秋季养生重在滋阴润肺。推荐几种润燥食疗方，帮助您度过干燥的秋天。

一、秋季气候特点与养生原则
秋季气候干燥，容易耗伤人体津液，出现：
- 口干咽燥
- 皮肤干燥
- 干咳少痰
- 便秘
- 鼻出血

养生原则：滋阴润燥，养肺生津

二、润燥食疗方推荐
1. 银耳莲子羹
   - 原料：银耳20克，莲子30克，冰糖适量
   - 做法：
     1. 银耳泡发，撕成小朵
     2. 莲子洗净，去心
     3. 将银耳、莲子放入锅中，加水煮沸
     4. 转小火炖煮1小时
     5. 加入冰糖，继续煮10分钟
   - 功效：滋阴润肺，养心安神
   - 适宜人群：阴虚燥咳，失眠多梦者

2. 百合粥
   - 原料：鲜百合50克（或干百合20克），粳米100克，冰糖适量
   - 做法：
     1. 百合洗净，粳米淘净
     2. 将粳米、百合放入锅中，加水煮沸
     3. 转小火煮至粥稠
     4. 加入冰糖调味
   - 功效：润肺止咳，清心安神
   - 适宜人群：干咳少痰，心烦失眠者

3. 雪梨川贝汤
   - 原料：雪梨1个，川贝母5克，冰糖适量
   - 做法：
     1. 雪梨去皮去核，切块
     2. 川贝母研成粉末
     3. 将雪梨、川贝粉放入碗中，加冰糖
     4. 隔水炖煮30分钟
   - 功效：清热润肺，化痰止咳
   - 适宜人群：燥热咳嗽，咽喉肿痛者

4. 蜂蜜柚子茶
   - 原料：柚子1个，蜂蜜500克，冰糖适量
   - 做法：
     1. 柚子皮洗净，切丝
     2. 柚子肉剥出，去籽
     3. 将柚子皮、柚子肉、冰糖放入锅中
     4. 加水煮至浓稠
     5. 放凉后加入蜂蜜
   - 功效：理气化痰，润肺止咳
   - 适宜人群：咳嗽痰多，胸闷者

三、秋季养生食材推荐
1. 白色食物：银耳、百合、山药、白萝卜
2. 润肺水果：梨、柿子、荸荠、甘蔗
3. 滋阴药材：沙参、麦冬、玉竹、石斛

四、秋季养生注意事项
1. 多喝水：每日饮水量不少于2000ml
2. 少食辛辣：避免加重燥热
3. 适当运动：如散步、太极拳
4. 保证睡眠：早睡早起
5. 保持湿度：使用加湿器

五、不同体质调理建议
1. 阴虚体质：多食滋阴食物，如银耳、百合
2. 气虚体质：适当食用山药、大枣
3. 湿热体质：少食甜腻，多食清热食物

结语
秋季养生，润燥为先。通过合理的食疗，可以有效缓解秋燥带来的不适，保持身体健康。记住，食疗虽好，也要因人而异，如有不适请及时就医。""",
            "author": "王清任",
            "category": "seasonal",
            "season": "autumn",
            "tags": "秋季,润燥,食疗,滋阴,润肺",
            "view_count": 1100
        },
        {
            "title": "冬季补肾养生指南",
            "content": """冬季是补肾的最佳时节。中医认为肾为先天之本，冬季养肾有助于增强体质，预防疾病。

一、冬季养肾的重要性
冬季对应肾脏，此时养肾事半功倍。肾藏精，主生长、发育、生殖，是人体生命活动的根本。

二、补肾食物推荐
1. 黑色食物：黑豆、黑芝麻、黑米
2. 坚果类：核桃、栗子、腰果
3. 海产品：海参、虾、牡蛎
4. 肉类：羊肉、牛肉、鸡肉

三、冬季养生食谱
1. 黑豆猪骨汤
2. 核桃粥
3. 羊肉炖萝卜

四、养生建议
1. 早睡晚起，顺应天时
2. 适当运动，微微出汗
3. 注意保暖，保护阳气

冬季养肾，健康过冬。""",
            "author": "孙思邈",
            "category": "seasonal",
            "season": "winter",
            "tags": "冬季,补肾,养生,中医",
            "view_count": 950
        },
        {
            "title": "中医体质辨识与调理",
            "content": """中医将人的体质分为九种，了解自己的体质有助于针对性调理。

一、九种体质类型
1. 平和质：健康状态
2. 气虚质：容易疲乏
3. 阳虚质：畏寒怕冷
4. 阴虚质：口干咽燥
5. 痰湿质：形体肥胖
6. 湿热质：面垢油光
7. 血瘀质：肤色晦暗
8. 气郁质：情绪忧郁
9. 特禀质：过敏体质

二、体质辨识方法
通过中医四诊（望、闻、问、切）和体质问卷进行辨识。

三、调理原则
1. 气虚质：补气健脾
2. 阳虚质：温阳散寒
3. 阴虚质：滋阴清热
4. 痰湿质：化痰祛湿
5. 湿热质：清热利湿
6. 血瘀质：活血化瘀
7. 气郁质：疏肝理气
8. 特禀质：固表祛风

四、生活调理建议
根据体质类型调整饮食、运动和生活习惯。

了解体质，精准调理，健康生活。""",
            "author": "华佗",
            "category": "knowledge",
            "season": None,
            "tags": "体质,辨识,调理,中医养生",
            "view_count": 1200
        },
        {
            "title": "夏季清热解暑养生法",
            "content": """夏季炎热，容易中暑。中医夏季养生重在清热解暑，养心安神。

一、夏季养生原则
1. 清热解暑
2. 养心安神
3. 健脾祛湿

二、消暑食物推荐
1. 西瓜：清热解暑
2. 绿豆：清热解毒
3. 荷叶：清暑利湿
4. 苦瓜：清热明目

三、夏季养生食谱
1. 绿豆汤
2. 冬瓜荷叶汤
3. 苦瓜炒蛋

四、养生建议
1. 避免暴晒
2. 适当午休
3. 多喝水
4. 保持心情平静

清凉一夏，健康养生。""",
            "author": "扁鹊",
            "category": "seasonal",
            "season": "summer",
            "tags": "夏季,清热,解暑,养生",
            "view_count": 850
        },
        {
            "title": "中医经络养生基础知识",
            "content": """经络是中医理论的重要组成部分，了解经络有助于养生保健。

一、什么是经络
经络是运行气血、联系脏腑和体表及全身各部的通道。

二、主要经络系统
1. 十二正经
2. 奇经八脉
3. 十五络脉

三、常用保健穴位
1. 足三里：强壮要穴
2. 合谷穴：镇痛要穴
3. 关元穴：补益要穴
4. 内关穴：宁心要穴

四、经络养生方法
1. 穴位按摩
2. 艾灸保健
3. 拔罐疗法
4. 刮痧调理

五、注意事项
经络养生需在专业人士指导下进行。

掌握经络知识，开启健康之门。""",
            "author": "皇甫谧",
            "category": "knowledge",
            "season": None,
            "tags": "经络,养生,穴位,中医",
            "view_count": 780
        },
        {
            "title": "中医食疗养生原则",
            "content": """食疗是中医养生的重要组成部分，通过饮食调理可以达到防病治病的目的。

一、食疗基本原则
1. 药食同源
2. 辨证施食
3. 三因制宜（因人、因时、因地）

二、常见食材功效
1. 生姜：散寒解表
2. 大枣：补中益气
3. 山药：健脾养胃
4. 枸杞：滋补肝肾

三、四季食疗
1. 春季：养肝为主
2. 夏季：清热解暑
3. 秋季：滋阴润肺
4. 冬季：温阳补肾

四、食疗方举例
1. 生姜红糖水：驱寒暖胃
2. 大枣粥：补血安神
3. 山药粥：健脾养胃

五、注意事项
食疗需长期坚持，不可急于求成。

食养结合，健康长寿。""",
            "author": "孟诜",
            "category": "knowledge",
            "season": None,
            "tags": "食疗,养生,中医,饮食",
            "view_count": 920
        }
    ]

    # 清空现有数据
    Article.query.delete()

    # 导入新数据
    count = 0
    for data in articles_data:
        article = Article(**data)
        db.session.add(article)
        count += 1

    db.session.commit()
    print(f"✓ 成功导入 {count} 条文章数据")


def create_test_users():
    """创建测试用户"""
    print("\n开始创建测试用户...")

    test_users = [
        {
            "username": "testuser",
            "password": generate_password_hash("test123"),
            "email": "test@example.com",
            "phone": "13800138000",
            "gender": "unknown",
            "constitution_type": "平和质"
        },
        {
            "username": "zhongyishi",
            "password": generate_password_hash("doctor123"),
            "email": "doctor@tcm.com",
            "phone": "13900139000",
            "gender": "male",
            "constitution_type": "气虚质"
        },
        {
            "username": "yangsheng",
            "password": generate_password_hash("health123"),
            "email": "health@tcm.com",
            "phone": "13600136000",
            "gender": "female",
            "constitution_type": "阳虚质"
        }
    ]

    count = 0
    for user_data in test_users:
        # 检查用户是否已存在
        existing_user = User.query.filter_by(username=user_data["username"]).first()
        if not existing_user:
            user = User(
                username=user_data["username"],
                password=user_data["password"],
                email=user_data["email"],
                phone=user_data["phone"],
                gender=user_data.get("gender", "unknown"),
                constitution_type=user_data.get("constitution_type")
            )
            db.session.add(user)
            count += 1

    db.session.commit()
    print(f"✓ 成功创建 {count} 个测试用户")


def import_from_csv():
    """从CSV文件导入数据（可选功能）"""
    print("\n可选：从CSV文件导入数据")

    # 检查是否有CSV文件
    csv_files = {
        'medicines': 'data/medicines.csv',
        'acupoints': 'data/acupoints.csv',
        'articles': 'data/articles.csv'
    }

    for data_type, file_path in csv_files.items():
        if os.path.exists(file_path):
            print(f"找到{data_type}的CSV文件: {file_path}")
            # 这里可以添加CSV导入逻辑
            # import_csv_data(file_path, data_type)
        else:
            print(f"未找到{data_type}的CSV文件: {file_path}")
            print("将使用内置的示例数据")


def print_image_instructions():
    """打印图片安装说明（仅中药和穴位）"""
    print("\n" + "=" * 60)
    print("图片安装说明（文章不需要图片）")
    print("=" * 60)
    print("\n请将您的图片文件放入以下目录：")

    print("\n1. 中药图片（放入 static/images/medicines/ 目录）：")
    medicines = [
        "renshen.jpg    - 人参",
        "gouqizi.jpg    - 枸杞子",
        "danggui.jpg    - 当归",
        "huangqi.jpg    - 黄芪",
        "gancao.jpg     - 甘草",
        "jinyinhua.jpg  - 金银花",
        "juhua.jpg      - 菊花",
        "sanqi.jpg      - 三七",
        "fuling.jpg     - 茯苓",
        "chenpi.jpg     - 陈皮"
    ]
    for medicine in medicines:
        print(f"   {medicine}")

    print("\n2. 穴位图片（放入 static/images/acupoints/ 目录）：")
    acupoints = [
        "zusanli.jpg    - 足三里",
        "hegu.jpg       - 合谷",
        "guanyuan.jpg   - 关元",
        "zhongwan.jpg   - 中脘",
        "qihai.jpg      - 气海",
        "sanyinjiao.jpg - 三阴交",
        "taichong.jpg   - 太冲",
        "neiguan.jpg    - 内关",
        "yongquan.jpg   - 涌泉",
        "baihui.jpg     - 百会"
    ]
    for acupoint in acupoints:
        print(f"   {acupoint}")

    print("\n" + "-" * 60)
    print("提示：")
    print("1. 文章不需要图片，所以没有列出文章图片")
    print("2. 如果暂时没有图片，网站会显示默认图标")
    print("3. 图片尺寸建议：300×200像素，JPG格式")
    print("4. 您可以在任何时候添加或替换图片文件")
    print("=" * 60)


def main():
    """主函数"""
    print("=" * 60)
    print("中医科普网站数据导入工具")
    print("=" * 60)

    # 创建必要的目录
    create_directories()

    # 创建Flask应用上下文
    with app.app_context():
        # 创建数据库表
        db.create_all()
        print("\n✓ 数据库表已创建")

        # 导入数据
        import_medicines()
        import_acupoints()
        import_articles()

        # 创建测试用户
        create_test_users()

        # 可选：从CSV导入
        import_from_csv()

        # 打印图片安装说明
        print_image_instructions()

        print("\n" + "=" * 60)
        print("数据导入完成！")
        print("=" * 60)

        # 显示统计信息
        medicine_count = Medicine.query.count()
        acupoint_count = Acupoint.query.count()
        article_count = Article.query.count()
        user_count = User.query.count()

        print(f"\n📊 数据统计:")
        print(f"   中药数量: {medicine_count}")
        print(f"   穴位数量: {acupoint_count}")
        print(f"   文章数量: {article_count}")
        print(f"   用户数量: {user_count}")

        print("\n🚀 现在您可以:")
        print("   1. 运行Flask应用: python app.py 或 flask run")
        print("   2. 访问网站: http://localhost:5000")
        print("   3. 使用测试账号登录:")
        print("      - 用户名: testuser, 密码: test123")
        print("      - 用户名: zhongyishi, 密码: doctor123")
        print("      - 用户名: yangsheng, 密码: health123")

        print("\n💡 温馨提示:")
        print("   • 请根据上面的说明将您的图片放入对应目录")
        print("   • 文章没有图片，所以不需要准备文章图片")
        print("   • 如果没有中药和穴位图片，网站会显示默认图标")
        print("   • 您可以在 templates 中修改前端显示")


if __name__ == "__main__":
    main()