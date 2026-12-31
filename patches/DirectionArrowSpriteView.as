package com.ankamagames.boufbowl.client.match.strategic.view.field.arrow
{
   import as3.collections.ArrayList;
   import as3.collections.IArrayList;
   import as3.collections.IList;
   import as3.collections.iterators.IIterator;
   import com.ankamagames.boufbowl.client.application.IColorScheme;
   import com.ankamagames.boufbowl.client.match.IMatchColorScheme;
   import com.ankamagames.boufbowl.protocol.BoufbowlerStatus;
   import com.ankamagames.boufbowl.protocol.RegularOrderData.Element;
   import com.ankamagames.boufbowl.ui.components.order.arrow.ColorableArrow;
   import com.ankamagames.xgaming.utils.math.geom.Point2;
   import com.netease.protobuf.Int64;
   import flash.display.Sprite;
   import flash.filters.ColorMatrixFilter;

   public class DirectionArrowSpriteView extends Sprite
   {

      private var _active:Boolean;

      private var _boufbowlerId:Int64;

      private var _colorScheme:IColorScheme;

      private var _matchColorScheme:IMatchColorScheme;

      private var _greyArrow:ColorableArrow;

      private var _coloredArrow:ColorableArrow;

      private var _greyPartDisplayed:Boolean;

      private var _colorMatrixGreyscale:ColorMatrixFilter = new ColorMatrixFilter([0.3086,0.6094,0.082,0,0,0.3086,0.6094,0.082,0,0,0.3086,0.6094,0.082,0,0,0,0,0,1,0]);

      public function DirectionArrowSpriteView(param1:Int64, param2:int, param3:IColorScheme, param4:IMatchColorScheme)
      {
         super();
         this._boufbowlerId = param1;
         this._colorScheme = param3;
         this._matchColorScheme = param4;
         this.init(param2);
      }

      public function set active(param1:Boolean) : void
      {
         this._active = param1;
         this.updateGreyArrowVisibility();
      }

      public function get boufbowlerId() : Int64
      {
         return this._boufbowlerId;
      }

      public function set grayscale(param1:Boolean) : void
      {
         this.changeSaturation(param1);
      }

      public function update(param1:Point2, param2:Point2, param3:Number, param4:IList, param5:int, param6:Boolean) : void
      {
         if(param1.equals(param2))
         {
            visible = false;
            return;
         }
         visible = true;
         x = param1.x;
         y = param1.y;
         this.grayscale = param5 == BoufbowlerStatus.KO && !param4.hasItem(Element.WATER) || param6;
         this.updateColoredArrow(param1,param2,param3,param4);
         this._greyPartDisplayed = param3 < 1;
         this.updateGreyArrowVisibility();
         if(this._greyPartDisplayed)
         {
            this.updateGreyArrow(param1,param2);
         }
      }

      private function init(param1:int) : void
      {
         visible = false;
         this._active = false;
         this._greyPartDisplayed = false;
         this._greyArrow = new ColorableArrow();
         this._coloredArrow = new ColorableArrow();
         var _loc2_:IArrayList = new ArrayList();
         _loc2_.addItem(this._matchColorScheme.directionArrowDisabledPillsColor);
         this._greyArrow.arrowColors = _loc2_.toArray();
         this._greyArrow.arrowhead.visible = false;
         this._coloredArrow.arrowhead.color = this._matchColorScheme.getSideColor(param1);
         addChild(this._greyArrow);
         addChild(this._coloredArrow);
      }

      private function updateColoredArrow(param1:Point2, param2:Point2, param3:Number, param4:IList) : void
      {
         var _loc11_:int = 0;
         var _loc5_:Number = param2.y - param1.y;
         var _loc6_:Number = param2.x - param1.x;
         var _loc7_:Number = Math.sqrt(_loc5_ * _loc5_ + _loc6_ * _loc6_);
         if(param3 != 0)
         {
            _loc7_ *= param3;
         }
         var _loc8_:Number = Math.atan2(_loc5_,_loc6_) / Math.PI * 180;
         var _loc9_:IArrayList = new ArrayList();
         var _loc10_:IIterator = param4.getIterator();
         while(_loc10_.hasNext())
         {
            _loc11_ = _loc10_.getNext();
            _loc9_.addItem(this._colorScheme.getElementColor(_loc11_));
         }
         this._coloredArrow.size = _loc7_;
         this._coloredArrow.rotation = _loc8_;
         this._coloredArrow.arrowColors = _loc9_.toArray();
      }

      private function updateGreyArrow(param1:Point2, param2:Point2) : void
      {
         var _loc3_:Number = param2.y - param1.y;
         var _loc4_:Number = param2.x - param1.x;
         var _loc5_:Number = Math.sqrt(_loc3_ * _loc3_ + _loc4_ * _loc4_);
         var _loc6_:Number = Math.atan2(_loc3_,_loc4_) / Math.PI * 180;
         this._greyArrow.size = _loc5_;
         this._greyArrow.rotation = _loc6_;
      }

      private function updateGreyArrowVisibility() : void
      {
         this._greyArrow.visible = this._active && this._greyPartDisplayed;
      }

      private function changeSaturation(param1:Boolean) : void
      {
         var _loc2_:Array = param1 ? [this._colorMatrixGreyscale] : [];
         this.filters = _loc2_;
      }
   }
}
