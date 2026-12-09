"""Display-only Chinese for the frozen 64-prompt pilot; fails on unknown text.

Never changes the source panel, scoring questions, aliases or reference labels.
English remains available as the source wording. Not a new gold decomposition.
"""
import argparse
import json
from pathlib import Path
import re

try:
    from .run_geneval2_scores import file_hash, publish
except ImportError:
    from run_geneval2_scores import file_hash, publish

PROMPTS = {
 'a truck in front of a toy': '一辆卡车在一个玩具前面。',
 'seven plastic dogs': '七只塑料制的狗。',
 'seven metal cows': '七头金属制的牛。',
 'three red croissants': '三个红色的牛角面包。',
 'three metal mushrooms': '三个金属制的蘑菇。',
 'a pig and six clocks': '一头猪和六个钟。',
 'two blue cars': '两辆蓝色的汽车。',
 'five white violins': '五把白色的小提琴。',
 'seven motorcycles and three dogs': '七辆摩托车和三只狗。',
 'a violin and three sparkling monkeys': '一把小提琴和三只闪闪发光的猴子。',
 'a mushroom under five backpacks': '一个蘑菇在五个背包下面。',
 'three bagels under a violin': '三个贝果面包在一把小提琴下面。',
 'a brown flamingo playing with a cow': '一只棕色的火烈鸟在和一头牛玩耍。',
 'a glass toy and a spotted croissant': '一个玻璃制的玩具和一个带斑点的牛角面包。',
 'a white violin and a red bicycle': '一把白色的小提琴和一辆红色的自行车。',
 'a croissant and six black toys': '一个牛角面包和六个黑色的玩具。',
 'seven cows and a donut and a purple mushroom': '七头牛、一个甜甜圈和一个紫色的蘑菇。',
 'a white motorcycle and two striped flowers': '一辆白色的摩托车和两朵带条纹的花。',
 'four clocks and five spotted turtles': '四个钟和五只带斑点的乌龟。',
 'a stone rabbit behind a checkered suitcase': '一只石头制的兔子在一个带格纹的行李箱后面。',
 'seven green bears chasing a monkey': '七只绿色的熊在追赶一只猴子。',
 'a glass lion and a bear and four kangaroos': '一只玻璃制的狮子、一只熊和四只袋鼠。',
 'a purple pig and seven red trucks': '一头紫色的猪和七辆红色的卡车。',
 'a spotted truck on top of four rabbits': '一辆带斑点的卡车在四只兔子上面。',
 'five pink pigs under three monkeys': '五头粉色的猪在三只猴子下面。',
 'three yellow monkeys on top of a green clock': '三只黄色的猴子在一个绿色的钟上面。',
 'three bears, and a penguin under a yellow bird': '三只熊，以及一只在一只黄色小鸟下面的企鹅。',
 'five red mushrooms under two bagels': '五个红色的蘑菇在两个贝果面包下面。',
 'a metal raccoon, and a pig behind a stone motorcycle': '一只金属制的浣熊，以及一头在一辆石头制的摩托车后面的猪。',
 'six croissants and a red pig and a green raccoon': '六个牛角面包、一头红色的猪和一只绿色的浣熊。',
 'five plastic mushrooms and seven spotted trucks': '五个塑料制的蘑菇和七辆带斑点的卡车。',
 'six striped lions in front of seven suitcases': '六只带条纹的狮子在七个行李箱前面。',
 'two red motorcycles under six plastic kangaroos': '两辆红色的摩托车在六只塑料制的袋鼠下面。',
 'six sheeps under three blue cars, and a motorcycle': '六只绵羊在三辆蓝色的汽车下面，另外还有一辆摩托车。',
 'five wooden rabbits to the left of a yellow truck, and a kangaroo': '五只木头制的兔子在一辆黄色的卡车左边，另外还有一只袋鼠。',
 'five wooden motorcycles to the left of five pink cows': '五辆木头制的摩托车在五头粉色的牛左边。',
 'a elephant and three red umbrellas and two metal motorcycles': '一头大象、三把红色的伞和两辆金属制的摩托车。',
 'a stone violin behind six donuts behind a flower': '一把石头制的小提琴在六个甜甜圈后面，这六个甜甜圈在一朵花后面。',
 'a horse to the left of six candles behind a brown croissant': '一匹马在六根蜡烛左边，这六根蜡烛在一个棕色的牛角面包后面。',
 'a black mushroom and four elephants and five purple suitcases': '一个黑色的蘑菇、四头大象和五个紫色的行李箱。',
 'seven chairs, and four sheeps to the right of three metal violins': '七把椅子，以及四只在三把金属制的小提琴右边的绵羊。',
 'six flowers, and three pink kangaroos to the left of seven raccoons': '六朵花，以及三只在七只浣熊左边的粉色袋鼠。',
 'seven candles, and two blue guitars on top of five birds': '七根蜡烛，以及两把在五只鸟上面的蓝色吉他。',
 'five green bears under a metal bicycle, and seven guitars': '五只绿色的熊在一辆金属制的自行车下面，另外还有七把吉他。',
 'two green bears to the left of a car, and three metal birds': '两只绿色的熊在一辆汽车左边，另外还有三只金属制的鸟。',
 'four striped clocks, and a green flower behind a glass monkey': '四个带条纹的钟，以及一朵在一只玻璃制的猴子后面的绿色花。',
 'six kangaroos, and seven flamingos to the right of seven plastic bears': '六只袋鼠，以及七只在七只塑料制的熊右边的火烈鸟。',
 'three trucks under a blue monkey, and seven spotted cows': '三辆卡车在一只蓝色的猴子下面，另外还有七头带斑点的牛。',
 'a sheep jumping over four checkered cows under six wooden cars': '一只绵羊跳过四头带格纹的牛，这四头牛在六辆木头制的汽车下面。',
 'a checkered bicycle to the right of four brown cats, and three black clocks': '一辆带格纹的自行车在四只棕色的猫右边，另外还有三个黑色的钟。',
 'a stone penguin, and six stone elephants behind six metal cars': '一只石头制的企鹅，以及六头在六辆金属制的汽车后面的石头制的大象。',
 'six motorcycles behind four umbrellas under five checkered violins': '六辆摩托车在四把伞后面，这四把伞在五把带格纹的小提琴下面。',
 'a yellow truck on top of two black guitars, and four checkered zebras': '一辆黄色的卡车在两把黑色的吉他上面，另外还有四匹带格纹的斑马。',
 'three backpacks on top of seven stone zebras to the right of a plastic lion': '三个背包在七匹石头制的斑马上面，这七匹斑马在一只塑料制的狮子右边。',
 'four red turtles, and a pink flamingo to the right of five pink guitars': '四只红色的乌龟，以及一只在五把粉色吉他右边的粉色火烈鸟。',
 'six glass candles to the left of three sparkling suitcases behind a truck': '六根玻璃制的蜡烛在三个闪闪发光的行李箱左边，这三个行李箱在一辆卡车后面。',
 'two pink dogs jumping over five sparkling horses to the left of a brown car': '两只粉色的狗跳过五匹闪闪发光的马，这五匹马在一辆棕色的汽车左边。',
 'seven blue candles in front of three motorcycles under three purple sheeps': '七根蓝色的蜡烛在三辆摩托车前面，这三辆摩托车在三只紫色的绵羊下面。',
 'two kangaroos to the left of five white sheeps in front of four red trucks': '两只袋鼠在五只白色的绵羊左边，这五只绵羊在四辆红色的卡车前面。',
 'three white raccoons to the left of two stone violins, and two red umbrellas': '三只白色的浣熊在两把石头制的小提琴左边，另外还有两把红色的伞。',
 'seven green kangaroos under six brown umbrellas to the left of four toys': '七只绿色的袋鼠在六把棕色的伞下面，这六把伞在四个玩具左边。',
 'six blue kangaroos, and five green zebras in front of six sparkling birds': '六只蓝色的袋鼠，以及五匹在六只闪闪发光的鸟前面的绿色斑马。',
 'six brown flamingos on top of a brown koala to the right of three striped toys': '六只棕色的火烈鸟在一只棕色的考拉上面，这只考拉在三个带条纹的玩具右边。',
 'seven kangaroos in front of six metal turtles playing with five spotted cows': '七只袋鼠在六只金属制的乌龟前面，这六只乌龟在和五头带斑点的牛玩耍。',
}
NOUNS = {
 'backpack':'背包', 'bagel':'贝果面包', 'bear':'熊', 'bicycle':'自行车', 'bird':'鸟', 'candle':'蜡烛',
 'car':'汽车', 'cat':'猫', 'chair':'椅子', 'clock':'钟', 'cow':'牛', 'croissant':'牛角面包', 'dog':'狗',
 'donut':'甜甜圈', 'elephant':'大象', 'flamingo':'火烈鸟', 'flower':'花', 'guitar':'吉他', 'horse':'马',
 'kangaroo':'袋鼠', 'koala':'考拉', 'lion':'狮子', 'monkey':'猴子', 'motorcycle':'摩托车', 'mushroom':'蘑菇',
 'penguin':'企鹅', 'pig':'猪', 'rabbit':'兔子', 'raccoon':'浣熊', 'sheep':'绵羊', 'suitcase':'行李箱',
 'toy':'玩具', 'truck':'卡车', 'turtle':'乌龟', 'umbrella':'伞', 'violin':'小提琴', 'zebra':'斑马',
}
ATTRS={'black':'黑色的','blue':'蓝色的','brown':'棕色的','green':'绿色的','pink':'粉色的','purple':'紫色的',
       'red':'红色的','white':'白色的','yellow':'黄色的','plastic':'塑料制的','metal':'金属制的',
       'glass':'玻璃制的','stone':'石头制的','wooden':'木头制的','checkered':'带格纹的',
       'spotted':'带斑点的','striped':'带条纹的','sparkling':'闪闪发光的'}
NUMBERS={word:str(i) for i,word in enumerate(['zero','one','two','three','four','five','six','seven','eight','nine','ten'])}


def noun(word):
    if word in NOUNS:
        return NOUNS[word]
    if word.endswith('s') and word[:-1] in NOUNS:
        return NOUNS[word[:-1]]
    raise ValueError('unknown noun: '+word)


def question_zh(question):
    match = re.fullmatch(r'How many (\w+) are in the image\?', question)
    if match:
        return '图中有多少'+noun(match[1])+'？'
    match = re.fullmatch(r'Are there any (\w+) in the image\?', question)
    if match:
        return '图中有'+noun(match[1])+'吗？'
    match = re.fullmatch(r'(?:Is|Are) the (\w+) (.+)\?', question)
    if not match:
        raise ValueError('unknown question syntax: '+question)
    subject, pred = noun(match[1]), match[2]
    if pred in ATTRS:
        return subject+'是'+ATTRS[pred]+'吗？'
    relation = re.fullmatch(r'(in front of|to the left of|to the right of|on top of|under|behind|chasing|playing with|jumping over) the (\w+)', pred)
    if relation:
        rel, obj = relation[1], noun(relation[2])
        if rel=='chasing': return subject+'在追赶'+obj+'吗？'
        if rel=='playing with': return subject+'在和'+obj+'玩耍吗？'
        if rel=='jumping over': return subject+'在跳过'+obj+'吗？'
        where={'in front of':'前面','to the left of':'左边','to the right of':'右边','on top of':'上面','under':'下面','behind':'后面'}[rel]
        return subject+'在'+obj+where+'吗？'
    raise ValueError('unknown predicate: '+question)


def translate(panel):
    if len(panel)!=64 or {r['prompt'] for r in panel}!=set(PROMPTS):
        raise ValueError('only the frozen 64-prompt panel is supported')
    items=[]
    for row in panel:
        questions=[]
        for q,a in row['vqa_list']:
            target='是' if a=='Yes' else NUMBERS.get(a)
            if target is None: raise ValueError('unknown target answer: '+a)
            questions.append({'question_en':q,'question_zh':question_zh(q),'expected_en':a,'expected_zh':target})
        items.append({'prompt_id':row['prompt_id'],'prompt_en':row['prompt'],'prompt_zh':PROMPTS[row['prompt']], 'questions':questions})
    return {'schema_version':1,'translation_role':'agent_checked_display_aid_not_new_ground_truth','items':items}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=translate(json.loads(args.panel.read_text(encoding='utf-8')))
    result['panel_sha256']=file_hash(args.panel)
    result['translation_source_sha256']=file_hash(Path(__file__))
    publish(args.output,result)
    print(json.dumps({'kind':'display_translation_not_human_labels','prompts':len(result['items']),
                      'questions':sum(len(r['questions']) for r in result['items']),'output':str(args.output)}))
