#!/usr/bin/env python3
"""Builds Robot1_Controller.aia - an MIT App Inventor project (Android).

Import it at https://ai2.appinventor.mit.edu  ->  Projects -> Import project (.aia)
Then Build -> Android App (.apk) and install it on the phone.
"""
import json
import os
import zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = "Robot1_Controller"

ORANGE, DARKBG, PANEL, RED, CYAN, GREY, WHITE = (
    "&HFFFF6D00", "&HFF12161F", "&HFF263238", "&HFFD50000", "&HFF00B8D4", "&HFF455A64", "&HFFFFFFFF")

_uuid = [1000]


def comp(ctype, name, version, **props):
    _uuid[0] += 7919
    d = {"$Name": name, "$Type": ctype, "$Version": str(version), "Uuid": str(_uuid[0])}
    d.update({k: str(v) for k, v in props.items()})
    return d


def button(name, text, color=ORANGE, width=-1030, height=80, size=28, **kw):
    return comp("Button", name, 6, Text=text, BackgroundColor=color, TextColor=WHITE, FontBold="True",
                FontSize=size, Shape=1, Width=width, Height=height, **kw)


def hrow(name, children, **kw):
    d = comp("HorizontalArrangement", name, 3, AlignHorizontal=3, AlignVertical=2, Width=-2, **kw)
    d["$Components"] = children
    return d


def label(name, text, size=14, color=WHITE, bold=False, **kw):
    p = dict(Text=text, FontSize=size, TextColor=color, TextAlignment=1, Width=-2)
    if bold:
        p["FontBold"] = "True"
    p.update(kw)
    return comp("Label", name, 4, **p)


def gap(name, h=10):
    return comp("Label", name, 4, Height=h, Width=-2, Text="")


DPAD = [  # name, text, command, colour
    [("btnFL", "↖", "G", PANEL), ("btnF", "▲", "F", ORANGE), ("btnFR", "↗", "I", PANEL)],
    [("btnL", "◀", "L", ORANGE), ("btnStop", "■", "S", RED), ("btnR", "▶", "R", ORANGE)],
    [("btnBL", "↙", "H", PANEL), ("btnB", "▼", "B", ORANGE), ("btnBR", "↘", "J", PANEL)],
]


def build_scm():
    comps = [
        label("lblTitle", "ROBOT 1", 30, ORANGE, True),
        label("lblSub", "Bluetooth Controller", 13, "&HFF90A4AE"),
        gap("gap1", 8),
        hrow("rowConn", [
            comp("ListPicker", "lpConnect", 9, Text="CONNECT", BackgroundColor=CYAN, TextColor=WHITE,
                 FontBold="True", FontSize=16, Shape=1, Width=-1046, Height=52,
                 Title="Pick your HC-05 / HC-06"),
            comp("Label", "lblSp1", 4, Width=10, Text=""),
            button("btnDisconnect", "DISCONNECT", GREY, -1046, 52, 16),
        ]),
        label("lblStatus", "● Not connected", 15, "&HFFFF5252", True),
        label("lblDist", "Distance: -- cm", 16, CYAN, True),
        gap("gap2", 10),
    ]
    for i, row in enumerate(DPAD):
        kids = []
        for j, (n, t, _c, col) in enumerate(row):
            kids.append(button(n, t, col, -1028, 82, 30))
            if j < 2:
                kids.append(comp("Label", f"sp{i}{j}", 4, Width=8, Text=""))
        comps.append(hrow(f"rowPad{i}", kids))
        comps.append(gap(f"gapPad{i}", 8))
    comps += [
        label("lblSpeed", "Speed: 7", 15, WHITE, True),
        comp("Slider", "sldSpeed", 2, MinValue=1, MaxValue=10, ThumbPosition=7, Width=-1090,
             ColorLeft=ORANGE, ColorRight=GREY),
        gap("gap3", 10),
        hrow("rowModes", [
            button("btnManual", "MANUAL", PANEL, -1031, 55, 13),
            comp("Label", "spm1", 4, Width=6, Text=""),
            button("btnAvoid", "AUTO AVOID", PANEL, -1031, 55, 13),
            comp("Label", "spm2", 4, Width=6, Text=""),
            button("btnLine", "LINE FOLLOW", PANEL, -1031, 55, 13),
        ]),
        gap("gap4", 8),
        hrow("rowExtra", [
            button("btnLights", "\U0001F4A1 LIGHTS OFF", PANEL, -1046, 55, 14),
            comp("Label", "spx", 4, Width=10, Text=""),
            button("btnHorn", "\U0001F4E2 HORN", PANEL, -1046, 55, 14),
        ]),
        label("lblMode", "Mode: Manual", 14, "&HFF90A4AE"),
        gap("gap5", 10),
        label("lblAddons", "ADD-ONS  (gripper / pan sonar head)", 12, "&HFF90A4AE", True),
        hrow("rowAddon1", [
            button("btnClaw", "\u270B CLAW: OPEN", PANEL, -1046, 55, 14),
            comp("Label", "spa1", 4, Width=10, Text=""),
            button("btnArm", "\u2B07 ARM: DOWN", PANEL, -1046, 55, 14),
        ]),
        gap("gap6", 8),
        hrow("rowAddon2", [
            button("btnLookL", "\u25C0 LOOK", PANEL, -1046, 55, 14),
            comp("Label", "spa2", 4, Width=10, Text=""),
            button("btnLookR", "LOOK \u25B6", PANEL, -1046, 55, 14),
        ]),
        comp("BluetoothClient", "BluetoothClient1", 5, DelimiterByte=10),
        comp("Clock", "Clock1", 3, TimerInterval=200),
    ]
    form = comp("Form", "Screen1", 27, AppName=PROJ, Title="Robot 1 Controller", BackgroundColor=DARKBG,
                AlignHorizontal=3, Scrollable="True", ScreenOrientation="portrait", Sizing="Responsive",
                VersionName="1.1", VersionCode=2, PrimaryColor=ORANGE, PrimaryColorDark="&HFFE65100", AccentColor=CYAN,
                Theme="AppTheme", ShowListsAsJson="True")
    form["Uuid"] = "0"
    form["$Components"] = comps
    data = {"authURL": ["ai2.appinventor.mit.edu"], "YaVersion": "208", "Source": "Form", "Properties": form}
    return "#|\n$JSON\n" + json.dumps(data, ensure_ascii=True) + "\n|#"


# ---------------------------------------------------------------- blocks
def text(t):
    return f'<block type="text"><field name="TEXT">{escape(t)}</field></block>'


def num(n):
    return f'<block type="math_number"><field name="NUM">{n}</field></block>'


def boolean(b):
    return f'<block type="logic_boolean"><field name="BOOL">{"TRUE" if b else "FALSE"}</field></block>'


def nxt(stmts):
    """Chain a list of statement blocks (strings ending in </block>)."""
    if not stmts:
        return ""
    head, rest = stmts[0], stmts[1:]
    if rest:
        head = head[: -len("</block>")] + f"<next>{nxt(rest)}</next></block>"
    return head


def event(ctype, inst, ev, body, x=0, y=0):
    return (f'<block type="component_event" x="{x}" y="{y}"><mutation component_type="{ctype}" '
            f'is_generic="false" instance_name="{inst}" event_name="{ev}"></mutation>'
            f'<field name="COMPONENT_SELECTOR">{inst}</field>'
            f'<statement name="DO">{nxt(body)}</statement></block>')


def setp(ctype, inst, prop, value):
    return (f'<block type="component_set_get"><mutation component_type="{ctype}" set_or_get="set" '
            f'property_name="{prop}" is_generic="false" instance_name="{inst}"></mutation>'
            f'<field name="COMPONENT_SELECTOR">{inst}</field><field name="PROP">{prop}</field>'
            f'<value name="VALUE">{value}</value></block>')


def getp(ctype, inst, prop):
    return (f'<block type="component_set_get"><mutation component_type="{ctype}" set_or_get="get" '
            f'property_name="{prop}" is_generic="false" instance_name="{inst}"></mutation>'
            f'<field name="COMPONENT_SELECTOR">{inst}</field><field name="PROP">{prop}</field></block>')


def method(ctype, inst, meth, args=()):
    a = "".join(f'<value name="ARG{i}">{v}</value>' for i, v in enumerate(args))
    return (f'<block type="component_method"><mutation component_type="{ctype}" method_name="{meth}" '
            f'is_generic="false" instance_name="{inst}"></mutation>'
            f'<field name="COMPONENT_SELECTOR">{inst}</field>{a}</block>')


def gget(name):
    return f'<block type="lexical_variable_get"><field name="VAR">global {name}</field></block>'


def gset(name, value):
    return (f'<block type="lexical_variable_set"><field name="VAR">global {name}</field>'
            f'<value name="VALUE">{value}</value></block>')


def gdecl(name, value, x, y):
    return (f'<block type="global_declaration" x="{x}" y="{y}"><field name="NAME">{name}</field>'
            f'<value name="VALUE">{value}</value></block>')


def if_(cond, then, else_=None):
    m = '<mutation else="1"></mutation>' if else_ is not None else ""
    e = f'<statement name="ELSE">{nxt(else_)}</statement>' if else_ is not None else ""
    return (f'<block type="controls_if">{m}<value name="IF0">{cond}</value>'
            f'<statement name="DO0">{nxt(then)}</statement>{e}</block>')


def choose(cond, a, b):
    return (f'<block type="controls_choose"><value name="TEST">{cond}</value>'
            f'<value name="THENRETURN">{a}</value><value name="ELSERETURN">{b}</value></block>')


def compare(op, a, b):
    return (f'<block type="math_compare"><field name="OP">{op}</field>'
            f'<value name="A">{a}</value><value name="B">{b}</value></block>')


def join(*parts):
    v = "".join(f'<value name="ADD{i}">{p}</value>' for i, p in enumerate(parts))
    return f'<block type="text_join"><mutation items="{len(parts)}"></mutation>{v}</block>'


def negate(v):
    return f'<block type="logic_negate"><value name="BOOL">{v}</value></block>'


def color(hexrgb):
    return f'<block type="color_black"><field name="COLOR">#{hexrgb}</field></block>'


def send(v):
    return (f'<block type="procedures_callnoreturn"><mutation name="send"><arg name="c"></arg></mutation>'
            f'<field name="PROCNAME">send</field><value name="ARG0">{v}</value></block>')


CONNECTED = getp("BluetoothClient", "BluetoothClient1", "IsConnected")


def build_bky():
    B = []
    B.append(gdecl("cmd", text("S"), 20, 20))
    B.append(gdecl("held", boolean(False), 20, 70))
    B.append(gdecl("lights", boolean(False), 20, 120))
    B.append(gdecl("claw", boolean(False), 420, 20))
    B.append(gdecl("arm", boolean(False), 420, 70))

    # procedure send(c)
    body = if_(CONNECTED, [method("BluetoothClient", "BluetoothClient1", "SendText",
                                  ['<block type="lexical_variable_get"><field name="VAR">c</field></block>'])])
    B.append('<block type="procedures_defnoreturn" x="20" y="180"><mutation><arg name="c"></arg></mutation>'
             f'<field name="NAME">send</field><field name="VAR0">c</field>'
             f'<statement name="STACK">{body}</statement></block>')

    # connect
    B.append(event("ListPicker", "lpConnect", "BeforePicking", [
        setp("ListPicker", "lpConnect", "Elements",
             getp("BluetoothClient", "BluetoothClient1", "AddressesAndNames"))], 20, 320))
    B.append(event("ListPicker", "lpConnect", "AfterPicking", [
        if_(method("BluetoothClient", "BluetoothClient1", "Connect",
                   [getp("ListPicker", "lpConnect", "Selection")]),
            [setp("Label", "lblStatus", "Text", text("● Connected - Robot 1 ready")),
             setp("Label", "lblStatus", "TextColor", color("00E676")),
             send(text("#"))],
            [setp("Label", "lblStatus", "Text", text("● Connection failed - try again")),
             setp("Label", "lblStatus", "TextColor", color("FF5252"))])], 20, 420))
    B.append(event("Button", "btnDisconnect", "Click", [
        send(text("D")),
        method("BluetoothClient", "BluetoothClient1", "Disconnect"),
        setp("Label", "lblStatus", "Text", text("● Not connected")),
        setp("Label", "lblStatus", "TextColor", color("FF5252"))], 20, 640))

    # D-pad: press -> drive, release -> stop
    y = 760
    for row in DPAD:
        for name, _t, c, _col in row:
            if c == "S":
                B.append(event("Button", name, "Click", [
                    gset("held", boolean(False)), gset("cmd", text("S")), send(text("S"))], 20, y))
                y += 90
                continue
            B.append(event("Button", name, "TouchDown", [
                gset("cmd", text(c)), gset("held", boolean(True)), send(text(c))], 20, y))
            B.append(event("Button", name, "TouchUp", [
                gset("held", boolean(False)), gset("cmd", text("S")), send(text("S")), send(text("S"))],
                420, y))
            y += 120

    # repeat the held command (keeps the robot's failsafe happy) + read distance
    B.append(event("Clock", "Clock1", "Timer", [
        if_(gget("held"), [send(gget("cmd"))]),
        if_(CONNECTED, [
            if_(compare("GT", getp("BluetoothClient", "BluetoothClient1", "BytesAvailableToReceive"), num(0)),
                [setp("Label", "lblDist", "Text",
                      join(text("Distance: "),
                           method("BluetoothClient", "BluetoothClient1", "ReceiveText", [num(-1)]),
                           text(" cm")))])])], 820, 20))

    # speed slider 1..10 -> '1'..'9','q'
    tp = ('<block type="lexical_variable_get"><mutation><eventparam name="thumbPosition"></eventparam>'
          '</mutation><field name="VAR">thumbPosition</field></block>')
    rounded = f'<block type="math_round"><field name="OP">ROUND</field><value name="NUM">{tp}</value></block>'
    B.append(event("Slider", "sldSpeed", "PositionChanged", [
        setp("Label", "lblSpeed", "Text", join(text("Speed: "), rounded)),
        send(choose(compare("GTE", rounded, num(10)), text("q"), rounded))], 820, 300))

    # modes
    for btn, ch, txt in (("btnManual", "M", "Manual"), ("btnAvoid", "A", "Auto obstacle avoid"),
                         ("btnLine", "N", "Line follow")):
        B.append(event("Button", btn, "Click", [
            send(text(ch)), setp("Label", "lblMode", "Text", text("Mode: " + txt))], 820, 520 + 90 *
            ["btnManual", "btnAvoid", "btnLine"].index(btn)))

    # lights toggle + horn
    B.append(event("Button", "btnLights", "Click", [
        gset("lights", negate(gget("lights"))),
        send(choose(gget("lights"), text("WU"), text("wu"))),
        setp("Button", "btnLights", "Text",
             choose(gget("lights"), text("\U0001F4A1 LIGHTS ON"), text("\U0001F4A1 LIGHTS OFF")))], 820, 820))
    B.append(event("Button", "btnHorn", "TouchDown", [send(text("V"))], 820, 980))
    B.append(event("Button", "btnHorn", "TouchUp", [send(text("v"))], 820, 1040))

    # add-ons: claw and arm toggle, the pan head looks while a LOOK button is held
    B.append(event("Button", "btnClaw", "Click", [
        gset("claw", negate(gget("claw"))),
        send(choose(gget("claw"), text("C"), text("O"))),
        setp("Button", "btnClaw", "Text",
             choose(gget("claw"), text("\u270A CLAW: CLOSED"), text("\u270B CLAW: OPEN")))], 1220, 20))
    B.append(event("Button", "btnArm", "Click", [
        gset("arm", negate(gget("arm"))),
        send(choose(gget("arm"), text("E"), text("e"))),
        setp("Button", "btnArm", "Text",
             choose(gget("arm"), text("\u2B06 ARM: UP"), text("\u2B07 ARM: DOWN")))], 1220, 180))
    B.append(event("Button", "btnLookL", "TouchDown", [send(text("<"))], 1220, 340))
    B.append(event("Button", "btnLookL", "TouchUp", [send(text("^"))], 1220, 400))
    B.append(event("Button", "btnLookR", "TouchDown", [send(text(">"))], 1220, 460))
    B.append(event("Button", "btnLookR", "TouchUp", [send(text("^"))], 1220, 520))

    # start/stop the 200 ms clock with the connection
    B.append(event("Form", "Screen1", "Initialize", [
        setp("Clock", "Clock1", "TimerEnabled", boolean(True))], 820, 1120))

    return ('<xml xmlns="https://developers.google.com/blockly/xml">' + "".join(B) +
            '<yacodeblocks ya-version="208" language-version="33"></yacodeblocks></xml>')


PROPS = f"""#
#Robot 1 Controller
main=appinventor.ai_robot1.{PROJ}.Screen1
name={PROJ}
assets=../assets
source=../src
build=../build
versioncode=2
versionname=1.1
useslocation=False
aname=Robot1 Controller
sizing=Responsive
showlistsasjson=True
tutorialurl=
subsetjson=
actionbar=True
theme=AppTheme
color.primary=&HFFFF6D00
color.primary.dark=&HFFE65100
color.accent=&HFF00B8D4
"""


def main():
    out = os.path.join(HERE, f"{PROJ}.aia")
    base = f"src/appinventor/ai_robot1/{PROJ}/"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("youngandroidproject/project.properties", PROPS)
        z.writestr(base + "Screen1.scm", build_scm())
        z.writestr(base + "Screen1.bky", build_bky())
    print("wrote", out)


if __name__ == "__main__":
    main()
