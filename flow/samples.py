"""Original bilingual scripts for simulated community workshop video tasks.

Each take has three visible actions. A translation fault, when requested by
the caller, replaces the English caption for the middle action only.
"""

# A task has a shared opening and closing shot and two alternative middle
# shots. Each room uses the same instructions so takes can be compared.
_WORKSHOPS = (
    ("纸艺工坊", ("南窗纸艺室", "天井纸艺室"), (
        ("收纳纸星", ("从托盘里拿起一颗纸星", "Pick up a paper star from the tray."),
         ("合上盒盖", "Close the lid."), (
            ("放入左格", "把纸星放进盒子的左格",
             "Place the paper star in the left compartment of the box.",
             "Place the paper star in the right compartment of the box.",
             "方向颠倒", "画面中纸星落在左格，译文却指定了右格。"),
            ("放入右格", "把纸星放进盒子的右格",
             "Place the paper star in the right compartment of the box.",
             "Place the paper star in the left compartment of the box.",
             "方向颠倒", "原文要求放入右格，译文写成了左格。"),
         )),
        ("折叠方纸", ("把方纸彩色面朝下铺平", "Lay the square sheet flat, colored side down."),
         ("用指腹压实折痕", "Press along the crease with your fingertip."), (
            ("左右对折", "将左边缘折到右边缘",
             "Fold the left edge over to meet the right edge.",
             "Fold the right edge over to meet the left edge.",
             "方向颠倒", "被抬起的是左边缘，译文把两条边的角色写反了。"),
            ("上下对折", "将下边缘折到上边缘",
             "Fold the bottom edge up to meet the top edge.",
             "Fold the top edge down to meet the bottom edge.",
             "方向颠倒", "画面从下往上折，译文变成从上往下折。"),
         )),
        ("装饰贺卡", ("将贺卡正面朝上摆好", "Place the greeting card face up."),
         ("把贺卡插进展示架", "Slip the card into the display stand."), (
            ("贴两枚圆点", "在贺卡右上角贴两枚圆点贴纸",
             "Stick two dot stickers in the upper right corner of the card.",
             "Stick three dot stickers in the upper right corner of the card.",
             "数量不符", "右上角只贴了两枚圆点，译文多算一枚。"),
            ("贴三枚星星", "在贺卡左下角贴三枚星形贴纸",
             "Stick three star stickers in the lower left corner of the card.",
             "Stick two star stickers in the lower left corner of the card.",
             "数量不符", "左下角有三枚星形贴纸，译文只写了两枚。"),
         )),
    )),
    ("织物工坊", ("北窗布艺室", "长廊布艺室"), (
        ("整理线轴", ("打开木制收纳盒", "Open the wooden organizer."),
         ("把收纳盒推到桌角", "Slide the organizer to the corner of the table."), (
            ("收两轴蓝线", "将两轴蓝线并排放进盒中",
             "Set two spools of blue thread side by side in the box.",
             "Set four spools of blue thread side by side in the box.",
             "数量不符", "画面中并排放入两轴线，译文写成四轴。"),
            ("收三轴白线", "将三轴白线竖放进盒中",
             "Stand three spools of white thread upright in the box.",
             "Stand three skeins of white yarn upright in the box.",
             "术语偏差", "收纳的是绕在线轴上的缝纫线，译文却写成绞纱。"),
         )),
        ("绕好丝带", ("拿起一张绕线卡", "Pick up a ribbon winding card."),
         ("把丝带末端卡进缺口", "Tuck the end of the ribbon into the notch."), (
            ("绕两圈", "把红丝带在卡片上绕两圈",
             "Wrap the red ribbon around the card twice.",
             "Wrap the red ribbon around the card once.",
             "数量不符", "红丝带绕了两圈，译文少写了一圈。"),
            ("绕三圈", "把绿丝带在卡片上绕三圈",
             "Wrap the green ribbon around the card three times.",
             "Wrap the green ribbon around the card twice.",
             "数量不符", "绿丝带绕了三圈，译文写成两圈。"),
         )),
        ("固定布样", ("把两片布样叠放在一起", "Stack the two fabric swatches."),
         ("把布样放回样品盘", "Return the swatches to the sample tray."), (
            ("夹住上沿", "对齐上沿并用布夹夹紧",
             "Align the top edges and fasten them with a sewing clip.",
             "Align the top edges.",
             "动作遗漏", "译文只保留了对齐步骤，遗漏了布夹固定动作。"),
            ("夹住下沿", "对齐下沿并用布夹夹紧",
             "Align the bottom edges and fasten them with a sewing clip.",
             "Align the bottom edges and fasten them with a safety pin.",
             "术语偏差", "画面使用的是布夹，译文误写成安全别针。"),
         )),
    )),
    ("版画工坊", ("东侧印台室", "西侧印台室"), (
        ("印制图案", ("揭开印台盖", "Remove the lid from the ink pad."),
         ("将印章放回支架", "Put the stamp back on its stand."), (
            ("印树叶", "用树叶印章蘸取印泥并盖在纸上",
             "Ink the leaf stamp and press it onto the paper.",
             "Ink the leaf stamp.",
             "动作遗漏", "蘸取印泥后还要盖印，译文缺少后一个动作。"),
            ("印月亮", "用月亮印章蘸取印泥并盖在纸上",
             "Ink the moon stamp and press it onto the paper.",
             "Press the moon stamp onto the paper.",
             "动作遗漏", "译文省掉了盖印前蘸取印泥的步骤。"),
         )),
        ("滚匀油墨", ("握住胶辊手柄", "Grip the handle of the rubber roller."),
         ("把胶辊架到托座上", "Rest the roller on its holder."), (
            ("向左滚动", "在调墨板上从右向左滚动胶辊",
             "Roll the roller from right to left across the inking slab.",
             "Roll the roller from left to right across the inking slab.",
             "方向颠倒", "胶辊从右侧起步，译文反转了起点和终点。"),
            ("向右滚动", "在调墨板上从左向右滚动胶辊",
             "Roll the roller from left to right across the inking slab.",
             "Roll the roller from left to right across the printing plate.",
             "术语偏差", "胶辊接触的是调墨板，译文误写成印版。"),
         )),
        ("晾放印样", ("捏住印样的两个空白角", "Hold the print by its two blank corners."),
         ("慢慢松开双手", "Slowly release both hands."), (
            ("放在上层", "把印样平放到晾架上层",
             "Lay the print flat on the top shelf of the drying rack.",
             "Lay the print flat on the bottom shelf of the drying rack.",
             "方向颠倒", "画面把印样送到上层，译文写成下层。"),
            ("放在下层", "把印样放到晾架下层并抚平边角",
             "Place the print on the bottom shelf of the drying rack and smooth its corners.",
             "Place the print on the bottom shelf of the drying rack.",
             "动作遗漏", "下层位置译对了，抚平边角的动作缺失。"),
         )),
    )),
    ("装帧工坊", ("青石装帧室", "木窗装帧室"), (
        ("整理书芯", ("打开封皮", "Open the cover."),
         ("把书芯抵紧书脊", "Push the book block snugly against the spine."), (
            ("放两帖", "把两帖折好的书页放入封皮",
             "Place two folded signatures inside the cover.",
             "Place two loose sheets inside the cover.",
             "术语偏差", "书帖是一组折好的书页，不能译成两张散页。"),
            ("放三帖", "把三帖折好的书页放入封皮",
             "Place three folded signatures inside the cover.",
             "Place two folded signatures inside the cover.",
             "数量不符", "原文写明三帖，译文只保留了两帖。"),
         )),
        ("夹入书签", ("把样书翻到中间页", "Open the sample book to the middle."),
         ("合上样书", "Close the sample book."), (
            ("放左页", "把书签放在左页并露出顶端",
             "Place the bookmark on the left page with its top sticking out.",
             "Place the bookmark on the right page with its top sticking out.",
             "方向颠倒", "书签位于左页，译文写成右页。"),
            ("放右页", "把书签放在右页并将顶端拉出页边",
             "Place the bookmark on the right page and pull its top past the page edge.",
             "Place the bookmark on the right page.",
             "动作遗漏", "译文漏掉了从页边拉出书签顶端的动作。"),
         )),
        ("贴书脊签", ("将样书的书脊朝上", "Turn the sample book spine up."),
         ("用拇指压平标签", "Smooth the label with your thumb."), (
            ("贴在上端", "把蓝色标签贴到书脊上端",
             "Stick the blue label near the top of the spine.",
             "Stick the blue label near the top of the fore edge.",
             "术语偏差", "书脊用于装订，译文中的书口位于另一侧。"),
            ("贴在下端", "把白色标签贴到书脊下端",
             "Stick the white label near the bottom of the spine.",
             "Stick the white label near the top of the spine.",
             "方向颠倒", "白色标签贴在书脊下端，译文误写成上端。"),
         )),
    )),
)


def scenarios() -> list[dict]:
    """Return 48 independent scripts in stable scene/room/task/variant order."""
    result = []
    for scene, rooms, tasks in _WORKSHOPS:
        for room in rooms:
            for task, start, end, variants in tasks:
                for variant, zh, en, wrong, category, reason in variants:
                    result.append({
                        "scene": scene, "room": room, "task": task, "variant": variant,
                        "instruction": f"{start[0]}，{zh}，最后{end[0]}。",
                        "steps": [list(start), [zh, en], list(end)],
                        "wrong": wrong, "category": category, "reason": reason,
                    })
    return result
