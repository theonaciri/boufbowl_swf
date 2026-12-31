import subprocess
from pathlib import Path

from tools.build_tools import ffdec_jar, java_binary
from tools.game_config import load_config, startup_source
from tools.puppet_review.grid_video import ROWS


def main():
    work = Path(".local/cast").resolve()
    work.mkdir(exist_ok=True, parents=True)
    source = startup_source(
        Path("patches/StartUpApplicationCommand.as").read_text(), load_config()
    )
    inc = Path("tools/site_puppet_capture.as.inc").read_text()
    inc = inc.replace("eyes:uint", "eyes:uint,dir:int").replace(
        "animation),60", "animation),((dir+5)%6)*60"
    )
    inc = inc.replace(
        "function():String {\n            try {\n               var scale",
        "function(cx:Number,cy:Number,sz:Number):String {\n            try {\n               var scale",
    )
    inc = (
        inc[: inc.index("               var scale")]
        + """               var bitmap:flash.display.BitmapData=new flash.display.BitmapData(420,480,false,0xf6f3eb);
                   bitmap.draw(puppetDisplay,new flash.geom.Matrix(sz,0,0,sz,210-cx*sz,240-cy*sz),null,null,null,true);
                   var bytes:flash.utils.ByteArray=bitmap.getPixels(bitmap.rect);
                   bytes.compress();
    """
        + inc[inc.index("               bitmap.dispose") :]
    )
    inc += """
             flash.external.ExternalInterface.addCallback("direction",function(dir:int,anim:String):String {
                var obj:com.ankamagames.tiphon.display.TiphonSprite=puppetDisplay as com.ankamagames.tiphon.display.TiphonSprite;
                obj.setAnimationAndDirection(anim,dir);
                return "OK";
             });
    """
    inc = inc.replace(
        "Color3.fromRgbUInt(0xb51e27)",
        "Color3.fromRgbUInt((cls==505 || cls==506)?0x1c191a:0x901419)",
    )
    group = Path("tools/puppet_review/group.as.inc").read_text()
    inc += (
        Path("tools/puppet_review/sheet.as.inc").read_text()
        + group
        + inc[
            inc.index(
                '         flash.external.ExternalInterface.addCallback("puppetPNG"'
            ) : inc.index(
                '         flash.external.ExternalInterface.addCallback("direction"'
            )
        ]
        .replace("puppetPNG", "crewPixels")
        .replace("420,480", f"1120,{ROWS * 180}")
        .replace(
            "puppetDisplay,new flash.geom.Matrix(sz,0,0,sz,210-cx*sz,240-cy*sz)",
            "crewContainer,null",
        )
    )
    source = source.replace("createToolbar();", "createToolbar();\n" + inc, 1)
    startup = work / "StartUpApplicationCommand.as"
    startup.write_text(source)
    model = work / "BoufbowlerSprite.as"
    # The control client gives the skin number in place of the class.
    s = Path("patches/BoufbowlerSprite.as").read_text()
    number = "this._boufbowlerClass * 10 + this._gender"
    if s.count(number) != 1:
        raise ValueError("Check how BoufbowlerSprite chooses a skin")
    s = s.replace(number, "this._boufbowlerClass")
    model.write_text(s)
    subprocess.run(
        [
            str(java_binary(None)),
            "-jar",
            str(ffdec_jar(None)),
            "-replace",
            "bin/boufbowl-client-1.9.6.swf",
            str(work / "crew.swf"),
            "com.ankamagames.boufbowl.resolution.display.animation.BoufbowlerSprite",
            str(model),
            "com.ankamagames.boufbowl.client.application.controller.StartUpApplicationCommand",
            str(startup),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
