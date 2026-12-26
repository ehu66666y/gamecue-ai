"""Three synthetic game scenes. One shared category per pair, no inferred preferences."""


def words(zh, en):
    return [*zh.split("/"), *en.split("/")]


def item(key, label, generation, distance, horizontal, zh, en):
    return dict(id=key, label=label, generation=generation, distance=distance,
                player_distance=distance, horizontal=horizontal, alignment=0.72,
                names=words(zh, en), tags=[])


def scene(key, actor, addresses, verbs, items, absent):
    nouns = set(absent)
    for obj in items:
        obj["verbs"] = list(verbs)
        nouns.update([obj["label"], *obj["names"]])
    return dict(id=key, actor=actor, addresses=addresses, verbs=verbs, items=items,
                public_nouns=sorted(nouns))


def worlds():
    return [
        scene("rally", "jo", ["小乔", "乔", "Jo"], {
            "register": words("登记/签到/报到/注册/签个到/登个记/登记一下/录入名单",
                              "register/check in/sign in/enroll/check off/add to the roster/put on the roster/sign up"),
            "equip": words("发装备/配装备/配发装备/分发装备/发器材/发放装备/发套装备/发一下装备",
                           "equip/outfit/kit out/gear up/issue gear to/give equipment to/give gear to/hand out gear to"),
            "send": words("派出/出发/派出去/出动/调派/派去/派上场/派",
                          "dispatch/send out/deploy/send/send in/mobilize/send off/put to work"),
            "photo": words("拍照/拍张照/合影/照相/拍个照/拍合影/拍集体照/拍张照片",
                           "photograph/take a photo of/take a picture of/get a picture of/get a photo of/"
                           "take a group shot of/snap a picture of/snap a photo of"),
        }, [
            item("river", "河岸志愿队", 101, 2, -1,
                 "河岸队/河岸组/蓝队/蓝马甲队/蓝衣队/队伍/志愿队/志愿者小队",
                 "river crew/river team/blue team/blue crew/blue vests/crew/team/volunteer team"),
            item("hill", "山岗志愿队", 102, 9, 1,
                 "山岗队/山岗组/黄队/黄马甲队/黄衣队/队伍/志愿队/志愿者小队",
                 "hill crew/hill team/yellow team/yellow crew/yellow vests/crew/team/volunteer team"),
        ], words("林地志愿队/林地队/林地组/绿队/绿马甲队/绿衣队",
                 "forest crew/forest team/green team/green crew/green vests")),

        scene("dome", "lin", ["小林", "林工", "Lin"], {
            "focus": words("调焦/对焦/调焦距/调好焦/对好焦/调一下焦/调个焦/调一调焦距",
                           "focus/refocus/set the focus on/adjust the focus on/adjusting the focus on/"
                           "sharpen the focus on/fine-tune the focus on/correct the focus on"),
            "cap": words("盖上/盖好/盖起来/盖住/盖上镜盖/盖镜盖/盖好镜盖/扣上镜盖",
                         "cap/cover/put the cap on/put a cap on/put the cover on/replace the cap on/"
                         "put the lens cap on/fit the cap on"),
            "clean": words("清洁/擦拭/擦干净/擦一擦/擦一下/清理/擦擦/除尘",
                           "clean/wipe/dust/wipe down/clean up/dust off/give a wipe to/polish"),
            "inspect": words("检查/检查一下/查看/检查下/查验/排查/验一下/检查一遍",
                             "inspect/check/examine/look over/take a look at/test/check over/run a check on"),
        }, [
            item("silver", "银色天文望远镜", 201, 11, -1,
                 "银镜/银色望远镜/银色那台/银色镜筒/银筒/望远镜/天文望远镜/镜筒",
                 "silver telescope/silver scope/silver tube/silver one/silver instrument/telescope/scope/tube"),
            item("copper", "铜色天文望远镜", 202, 3, 1,
                 "铜镜/铜色望远镜/铜色那台/铜色镜筒/铜筒/望远镜/天文望远镜/镜筒",
                 "copper telescope/copper scope/copper tube/copper one/copper instrument/telescope/scope/tube"),
        ], words("黑色天文望远镜/黑镜/黑色望远镜/黑色那台/黑色镜筒/黑筒",
                 "black telescope/black scope/black tube/black one/black instrument")),

        scene("depot", "kit", ["阿奇", "小奇", "Kit"], {
            "weigh": words("称重/过秤/称一下/称一称/称称/上秤/称个重/称重量",
                           "weigh/put on the scale/get the weight of/check the weight of/record the weight of/"
                           "take the weight of/weigh in/find the weight of"),
            "stamp": words("盖章/盖个章/盖上章/打戳/盖戳/盖个戳/盖一下章/盖印",
                           "stamp/put a stamp on/mark with a stamp/apply a stamp to/add a stamp to/"
                           "put the stamp on/ink-stamp/press the stamp onto"),
            "seal": words("封箱/封口/封好/封起来/封上/封严/封住/封一下",
                          "seal/tape shut/seal up/seal shut/tape up/tape closed/close up/secure the lid on"),
            "wrap": words("包裹/裹膜/包起来/缠膜/包好/包一层膜/裹上膜/包膜",
                          "wrap/shrink-wrap/wrap up/plastic-wrap/wrap in film/shrink wrap/stretch-wrap/"
                          "put a wrap on"),
        }, [
            item("lemon", "柠檬货箱", 301, 4, 1,
                 "柠檬箱/柠檬那箱/柠檬木箱/柠檬箱子/柠檬那一箱/木箱/货箱/箱子",
                 "lemon crate/lemon box/crate of lemons/box of lemons/lemons/crate/box/fruit crate"),
            item("pear", "香梨货箱", 302, 13, -1,
                 "梨箱/香梨那箱/香梨木箱/香梨箱子/香梨箱/木箱/货箱/箱子",
                 "pear crate/pear box/crate of pears/box of pears/pears/crate/box/fruit crate"),
        ], words("李子货箱/李子箱/李子那箱/李子木箱/李子箱子/李子那一箱",
                 "plum crate/plum box/crate of plums/box of plums/plums")),
    ]
