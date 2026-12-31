package com.ankamagames.tiphon.engine
{
   import com.ankamagames.tiphon.display.FpsControler;
   import com.ankamagames.tiphon.types.DynamicSprite;
   import com.ankamagames.tiphon.types.ScriptedAnimation;
   import flash.display.DisplayObject;
   import flash.display.DisplayObjectContainer;
   import flash.display.MovieClip;
   import flash.display.Shape;
   import flash.display.SimpleButton;
   import flash.events.Event;
   import flash.events.TimerEvent;
   import flash.system.Capabilities;
   import flash.utils.Dictionary;
   import flash.utils.Timer;
   import flash.utils.getTimer;

   public class TiphonFpsManager
   {

      private static var _tiphonGarbageCollectorTimer:Timer = new Timer(60000);

      private static var _oldScriptedAnimation:Dictionary = new Dictionary(true);

      public function TiphonFpsManager()
      {
         super();
      }

      public static function init() : void
      {
         _tiphonGarbageCollectorTimer.addEventListener(TimerEvent.TIMER,onTiphonGarbageCollector);
         _tiphonGarbageCollectorTimer.start();
      }

      public static function addOldScriptedAnimation(param1:ScriptedAnimation, param2:Boolean = false) : void
      {
         if(param2)
         {
            _oldScriptedAnimation[param1] = 0;
            // A player drops its animation each time it turns. Without parent, Ruffle would
            // still run it until its memory is swept: it leaves alone what a button holds.
            if(param1 != null && param1.parent == null && Capabilities.playerType == "PlugIn") new SimpleButton(param1);
         }
         else
         {
            _oldScriptedAnimation[param1] = getTimer();
         }
      }

      private static function onTiphonGarbageCollector(param1:Event) : void
      {
         var _loc3_:Object = null;
         var _loc4_:ScriptedAnimation = null;
         var _loc2_:int = getTimer();
         for(_loc3_ in _oldScriptedAnimation)
         {
            _loc4_ = _loc3_ as ScriptedAnimation;
            if(_loc2_ - _oldScriptedAnimation[_loc4_] > 300000)
            {
               destroyScriptedAnimation(_loc4_);
            }
         }
      }

      private static function destroyScriptedAnimation(param1:ScriptedAnimation) : void
      {
         if(Boolean(param1) && !param1.parent)
         {
            param1.destroyed = true;
            if(param1.parent)
            {
               param1.parent.removeChild(param1);
            }
            param1.spriteHandler = null;
            eraseMovieClip(param1);
         }
      }

      private static function eraseMovieClip(param1:MovieClip) : void
      {
         var _loc2_:int = param1.totalFrames + 1;
         var _loc3_:int = 1;
         while(_loc3_ < _loc2_)
         {
            param1.gotoAndStop(_loc3_);
            eraseFrame(param1);
            _loc3_++;
         }
         param1.stop();
         if(param1.isControled)
         {
            FpsControler.uncontrolFps(param1);
         }
      }

      private static function eraseFrame(param1:DisplayObjectContainer) : void
      {
         var _loc3_:DisplayObject = null;
         var _loc4_:DisplayObject = null;
         var _loc2_:int = 0;
         while(param1.numChildren > _loc2_)
         {
            _loc4_ = param1.removeChildAt(_loc2_);
            if(_loc4_ == _loc3_)
            {
               _loc2_++;
            }
            _loc3_ = _loc4_;
            if(!(_loc4_ is DynamicSprite))
            {
               if(_loc4_ is ScriptedAnimation)
               {
                  destroyScriptedAnimation(param1 as ScriptedAnimation);
               }
               else if(_loc4_ is MovieClip)
               {
                  eraseMovieClip(_loc4_ as MovieClip);
               }
               else if(_loc4_ is DisplayObjectContainer)
               {
                  eraseFrame(_loc4_ as DisplayObjectContainer);
               }
               else if(_loc4_ is Shape)
               {
                  (_loc4_ as Shape).graphics.clear();
               }
            }
         }
      }
   }
}
