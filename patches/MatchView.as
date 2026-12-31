package com.ankamagames.boufbowl.client.match.view
{
   import com.ankamagames.boufbowl.client.facebook.view.FacebookScreenshotView;
   import com.ankamagames.boufbowl.client.match.end.view.EndBillboardView;
   import com.ankamagames.boufbowl.client.match.resolution.view.ResolutionView;
   import com.ankamagames.boufbowl.client.match.strategic.view.StrategicView;
   import com.ankamagames.xgaming.utils.display.DisplayListUtils;
   import flash.display.DisplayObject;
   import flash.display.DisplayObjectContainer;
   import flash.display.SimpleButton;
   import flash.display.Sprite;
   import flash.system.Capabilities;
   import flash.utils.Dictionary;

   public class MatchView extends Sprite
   {

      private var _mainViewLayer:DisplayObjectContainer;

      private var _strategicView:StrategicView;

      private var _resolutionView:DisplayObject;

      private var _endBillboardView:EndBillboardView;

      private var _waitingScreenView:WaitingScreenView;

      // Views which are not on screen, in the browser. See park.
      private var _parked:Dictionary = new Dictionary();

      public function MatchView(param1:StrategicView, param2:ResolutionView, param3:EndBillboardView, param4:WaitingScreenView, param5:FacebookScreenshotView)
      {
         super();
         this._strategicView = param1;
         this._resolutionView = param2;
         this._endBillboardView = param3;
         this._waitingScreenView = param4;
         this.init(param5);
      }

      public function displayStrategicView() : void
      {
         this.setMainView(this._strategicView);
         this._strategicView.changeWaitingMaskState(StrategicView.WAITINGMASKSTATE_INVISIBLE_CLICK);
      }

      public function displayResolutionView() : void
      {
         this.setMainView(this._resolutionView);
      }

      public function displayEndBillboardView() : void
      {
         this.setMainView(this._endBillboardView);
      }

      public function displayWaitingView() : void
      {
         this.setMainView(this._waitingScreenView);
      }

      public function displayWaitingSprite() : void
      {
         this._strategicView.changeWaitingMaskState(StrategicView.WAITINGMASKSTATE_VISIBLE_NOCLICK);
      }

      public function hideWaitingSprite() : void
      {
         this._strategicView.changeWaitingMaskState(StrategicView.WAITINGMASKSTATE_LESSVISIBLE_NOCLICK);
      }

      private function init(param1:FacebookScreenshotView) : void
      {
         this._mainViewLayer = new Sprite();
         this._mainViewLayer.name = "mainViewLayer";
         addChild(this._mainViewLayer);
         param1.x = 2;
         param1.y = 43;
         addChild(param1);
         this.displayStrategicView();
         this.park(this._resolutionView);
         this.park(this._endBillboardView);
         this.park(this._waitingScreenView);
      }

      private function setMainView(param1:DisplayObject) : void
      {
         var previous:DisplayObject = this._mainViewLayer.numChildren > 0 ? this._mainViewLayer.getChildAt(0) : null;
         DisplayListUtils.removeAllChildren(this._mainViewLayer);
         if(this._parked[param1] != null)
         {
            SimpleButton(this._parked[param1]).upState = null;
            delete this._parked[param1];
         }
         this._mainViewLayer.addChild(param1);
         if(previous != param1) this.park(previous);
      }

      // Ruffle runs the frames of a view without parent, at every frame of the game.
      // It leaves alone what a button holds, when that button is on no stage.
      private function park(view:DisplayObject) : void
      {
         if(view != null && Capabilities.playerType == "PlugIn") this._parked[view] = new SimpleButton(view);
      }
   }
}
