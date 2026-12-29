         // Export-only pose. Rotate the actual limb symbols in clip space after
         // capturing the untouched timeline. Never alter the match skeleton.
         flash.external.ExternalInterface.addCallback("sheetPose",function():String {
            if(flash.utils.getQualifiedClassName(puppetClip)!="AnimStatiqueSansCercle_3")return "WRONG CLIP";
            var changed:int=0;
            for(var k:int=0;k<puppetClip.numChildren;k++){
               var limb:flash.display.DisplayObject=puppetClip.getChildAt(k);
               var name:String=flash.utils.getQualifiedClassName(limb);
               var m:flash.geom.Matrix=limb.transform.matrix;
               if(name=="avantBrasG_3" || name=="mainG_3"){
                  m.translate(-5.3,32.4);
                  m.rotate(0.48);
                  m.translate(5.6,-29.4);
               }else if(name=="avantBrasD_3" || name=="mainD_3"){
                  m.translate(-2.95,1.35);
               }else if(name=="brasG_3"){m.translate(0.45,1.45);}else continue;
               limb.transform.matrix=m;
               changed++;
            }
            return String(changed);
         });
