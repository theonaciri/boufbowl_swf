package com.ankamagames.boufbowl.ui.components.order.arrow
{
   import flash.display.Graphics;
   import flash.display.Shape;
   import flash.display.Sprite;
   import flash.geom.Matrix;

   // Arrow of an order: coloured pills, then a head. Its symbol, ColorableArrowSprite,
   // holds 94 pills of four objects whatever the length. Ruffle visits every object at
   // each frame, so the pills are drawn here as one shape: see docs/PERFORMANCE.md.
   public class ColorableArrow extends Sprite
   {

      // Same measures as the symbol, in its pixels.
      private static const PILL_STEP:Number = 12.5;

      private static const PILL_SCALE:Number = 1.25;

      private static const PILLS_COUNT:int = 94;

      private var _arrowheadSprite:ColorableArrowhead;

      private var _pills:Shape;

      private var _arrowMask:Shape;

      private var _pillColors:Array;

      private var _arrowheadSize:Number;

      private var _size:Number;

      public function ColorableArrow()
      {
         super();
         this._pillColors = [];
         this._size = 0;
         this._pills = new Shape();
         this._arrowMask = new Shape();
         this._arrowheadSprite = new OrderArrowheadSprite();
         this._arrowheadSprite.transform.matrix = new Matrix(0.0001,0.6079,-0.6041,0.0001,-12,0);
         this._arrowheadSize = this._arrowheadSprite.width;
         addChild(this._pills);
         addChild(this._arrowMask);
         addChild(this._arrowheadSprite);
         this._pills.mask = this._arrowMask;
      }

      public function set size(param1:Number) : void
      {
         this._size = param1;
         this.updateLayout();
         this.drawPills();
      }

      public function set arrowColors(param1:Array) : void
      {
         this._pillColors = param1;
         this.drawPills();
      }

      public function get arrowhead() : ColorableArrowhead
      {
         return this._arrowheadSprite;
      }

      private function updateLayout() : void
      {
         var shown:Number = Math.max(0,this._size - this._arrowheadSize);
         this._arrowheadSprite.x = shown > 0 ? shown - this._arrowheadSize * 2 / 3 : this._arrowheadSize;
         this._arrowMask.graphics.clear();
         this._arrowMask.graphics.beginFill(0);
         this._arrowMask.graphics.drawRect(0,-15,shown,30);
         this._arrowMask.graphics.endFill();
      }

      private function drawPills() : void
      {
         // Ruffle does not refresh a cached parent when graphics change, only for this.
         this._pills.visible = false;
         this._pills.visible = true;
         this._pills.graphics.clear();
         if(this._pillColors.length == 0) return;
         var end:Number = Math.min(this._size - this._arrowheadSize,PILLS_COUNT * PILL_STEP);
         for(var index:int = 0; index * PILL_STEP < end; index++)
            drawPill(this._pills.graphics,index * PILL_STEP,this._pillColors[index % this._pillColors.length]);
      }

      private static function drawPill(graphics:Graphics, x:Number, color:uint) : void
      {
         graphics.lineStyle(0.05,0x66002c,0.25);
         graphics.beginFill(color,1);
         graphics.drawRoundRect(x,-4 * PILL_SCALE,10 * PILL_SCALE,8 * PILL_SCALE,8 * PILL_SCALE,8 * PILL_SCALE);
         graphics.endFill();
         graphics.lineStyle();
         graphics.beginFill(0xffffff,113 / 255);
         graphics.drawCircle(x + 3.8 * PILL_SCALE,-2 * PILL_SCALE,1.7 * PILL_SCALE);
         graphics.endFill();
      }
   }
}
