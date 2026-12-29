         var crew:Array=[];
         var crewClips:Array=[];
         var crewContainer:flash.display.Sprite=new flash.display.Sprite();
         flash.external.ExternalInterface.addCallback("crewAdd",function(cls:int,gender:int,hair:uint,skin:uint,eyes:uint):String {
            if(puppetProxy.state!=3)return "LOADING";
            if(crew.length==0){
               while(puppetStage.numChildren>0)puppetStage.removeChildAt(puppetStage.numChildren-1);
               puppetStage.addChild(crewContainer);
            }
            puppetModel=new com.ankamagames.boufbowl.resolution.display.animation.BoufbowlerSprite(cls,gender,0,Color3.fromRgbUInt(hair),Color3.fromRgbUInt(eyes),Color3.fromRgbUInt(skin),Color3.fromRgbUInt((cls==505 || cls==506)?0x1c191a:0x901419));
            puppetProvider=puppetModel.getAnimationProvider();
            puppetProvider.setAnimationAndAngle(new com.ankamagames.boufbowl.resolution.display.animation.AnimationKey("AnimStatique"),120);
            puppetDisplay=puppetProvider.currentAnimation;
            crewContainer.addChild(puppetDisplay);
            crew.push(puppetModel);
            return "OK";
         });
         flash.external.ExternalInterface.addCallback("crewSet",function(anim:String,dir:int,cx:Number,cy:Number,sz:Number):String {
            crewClips=[];
            for(var k:int=0;k<crew.length;k++){
               puppetProvider=crew[k].getAnimationProvider();
               puppetProvider.setAnimationAndAngle(new com.ankamagames.boufbowl.resolution.display.animation.AnimationKey(anim),((dir+5)%6)*60);
               puppetDisplay=puppetProvider.currentAnimation;
               puppetDisplay.scaleX=puppetDisplay.scaleY=sz;
               puppetDisplay.x=(k%7)*160+80-cx*sz;
               puppetDisplay.y=int(k/7)*180+88-cy*sz;
            }
            return "OK";
         });
         flash.external.ExternalInterface.addCallback("crewStatus",function(key:String):String {
            crewClips=[];
            var frames:int=0;
            for(var k:int=0;k<crew.length;k++){
               puppetClip=puppetFind(crew[k].getAnimationProvider().currentAnimation);
               if(puppetClip==null)return "WAIT "+k;
               if(flash.utils.getQualifiedClassName(puppetClip)!=key)return "WAIT "+k+" "+flash.utils.getQualifiedClassName(puppetClip);
               if(frames!=0 && frames!=puppetClip.totalFrames)return "COUNT";
               frames=puppetClip.totalFrames;
               crewClips.push(puppetClip);
            }
            return String(frames);
         });
         flash.external.ExternalInterface.addCallback("crewFrame",function(frame:int):String {
            puppetProxy.slowAnimations(0);
            for(var k:int=0;k<crewClips.length;k++){
               crewClips[k].gotoAndStop(frame);
               if(crewClips[k].currentFrame!=frame)return "ERROR";
            }
            return String(crewClips.length);
         });
