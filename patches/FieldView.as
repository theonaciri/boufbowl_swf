package com.ankamagames.boufbowl.client.match.strategic.view.field
{
   import flash.system.Capabilities;
   import as3.collections.IMap;
   import as3.collections.iterators.IIterator;
   import as3.collections.iterators.IMapIterator;
   import com.ankamagames.boufbowl.client.application.dragndrop.DragNDropperView;
   import com.ankamagames.boufbowl.client.application.sound.event.InterfaceSoundEvent;
   import com.ankamagames.boufbowl.client.application.sound.event.InterfaceSoundEvents;
   import com.ankamagames.boufbowl.client.match.IMatchColorScheme;
   import com.ankamagames.boufbowl.client.match.strategic.model.grid.CellModel;
   import com.ankamagames.boufbowl.client.match.strategic.model.grid.GridModel;
   import com.ankamagames.boufbowl.client.match.strategic.view.GridViewCoordConverter;
   import com.ankamagames.boufbowl.client.match.strategic.view.field.arrow.DirectionArrowSpriteView;
   import com.ankamagames.boufbowl.client.match.strategic.view.field.arrow.PassArrowSpriteView;
   import com.ankamagames.boufbowl.client.match.strategic.view.field.boufball.BoufballFieldRepresentationView;
   import com.ankamagames.boufbowl.client.match.strategic.view.field.boufbowler.BoufbowlerFieldRepresentationView;
   import com.ankamagames.boufbowl.client.match.strategic.view.field.indicator.ClassOrderIndicatorView;
   import com.ankamagames.boufbowl.match.strategic.field.FieldSprite;
   import com.ankamagames.boufbowl.match.strategic.field.OpponentArrowsLayer;
   import com.ankamagames.xgaming.utils.display.DisplayListUtils;
   import com.ankamagames.xgaming.utils.i18n.ITranslator;
   import com.ankamagames.xgaming.utils.math.geom.HexPoint;
   import com.ankamagames.xgaming.utils.math.geom.Point2;
   import flash.display.DisplayObjectContainer;
   import flash.display.Graphics;
   import flash.display.Shape;
   import flash.display.Sprite;
   import flash.filters.GlowFilter;

   public class FieldView extends FieldSprite
   {

      private var _orderPanel:OrderPanelView;

      private var _dragNDropper:DragNDropperView;

      private var _targetSelector:TargetSelectorSpriteView;

      private var _gridViewCoordConverter:GridViewCoordConverter;

      private var _translator:ITranslator;

      private var _colorScheme:IMatchColorScheme;

      // The grid is drawn as five shapes, not as 745 sprites of ten objects: Ruffle visits
      // every object at each frame, hidden or detached ones too. See docs/PERFORMANCE.md.
      private var _cellsLayer:Sprite;

      // Below the outlines, and apart: Ruffle does not refresh a cached layer when the
      // graphics of a child change.
      private var _zonesLayer:Sprite;

      private var _zonesShape:Shape;

      private var _highlight:Shape;

      private var _blink:Shape;

      // Colour and opacity of the coloured cells, by position.
      private var _zones:Object = {};

      private var _grid:GridModel;

      private var _passRangeLayer:Sprite;

      private var _boufbowlersLayer:Sprite;

      private var _ballLayer:Sprite;

      private var _directionArrowsLayer:Sprite;

      private var _passArrowsLayer:Sprite;

      private var _orderPanelLayer:Sprite;

      private var _targetSelectorLayer:Sprite;

      private var _opponentArrowsLayer:OpponentArrowsLayer;

      private var _opponentClassOrderIndicatorLayer:Sprite;

      public function FieldView(param1:GridModel, param2:OrderPanelView, param3:DragNDropperView, param4:TargetSelectorSpriteView, param5:GridViewCoordConverter, param6:ITranslator, param7:IMatchColorScheme)
      {
         super();
         this._orderPanel = param2;
         this._dragNDropper = param3;
         this._targetSelector = param4;
         this._gridViewCoordConverter = param5;
         this._translator = param6;
         this._colorScheme = param7;
         this.init(param1);
      }

      public function get cellsLayer() : Sprite
      {
         return this._cellsLayer;
      }

      public function set highlightedCell(param1:HexPoint) : void
      {
         this.light(this._highlight,param1);
      }

      public function set blinkingCell(param1:HexPoint) : void
      {
         this.light(this._blink,param1);
      }

      public function hasCell(param1:HexPoint) : Boolean
      {
         return this._grid.hasCell(param1);
      }

      public function addBoufball(param1:BoufballFieldRepresentationView) : void
      {
         this._ballLayer.addChild(param1);
      }

      public function addBoufbowler(param1:BoufbowlerFieldRepresentationView) : void
      {
         this._boufbowlersLayer.addChild(param1);
      }

      public function addClassOrderIndicator(param1:ClassOrderIndicatorView, param2:Boolean) : void
      {
         if(!param2)
         {
            this._opponentClassOrderIndicatorLayer.addChild(param1);
         }
      }

      public function addArrows(param1:DirectionArrowSpriteView, param2:PassArrowSpriteView, param3:Boolean) : void
      {
         if(param3)
         {
            this._directionArrowsLayer.addChild(param1);
            this._passArrowsLayer.addChild(param2);
         }
         else
         {
            DisplayObjectContainer(this._opponentArrowsLayer.animated["direction"]).addChild(param1);
            DisplayObjectContainer(this._opponentArrowsLayer.animated["pass"]).addChild(param2);
         }
      }

      public function bringDirectionArrowToFront(param1:DirectionArrowSpriteView) : void
      {
         DisplayListUtils.bringToFront(param1);
      }

      public function showOpponentLayer() : void
      {
         this._opponentArrowsLayer.visible = true;
         this._opponentArrowsLayer.gotoAndPlay(1);
         this._opponentClassOrderIndicatorLayer.visible = true;
         dispatchEvent(new InterfaceSoundEvent(InterfaceSoundEvents.OPPONENT_ARROWS_DISPLAY));
      }

      public function hideOpponentLayer() : void
      {
         this._opponentArrowsLayer.visible = false;
         this._opponentClassOrderIndicatorLayer.visible = false;
      }

      public function displayPlacementZones(param1:IMap) : void
      {
         var _loc3_:Array = null;
         var _loc4_:int = 0;
         var _loc5_:uint = 0;
         var _loc6_:Number = NaN;
         var _loc7_:HexPoint = null;
         var _loc2_:IMapIterator = param1.getMapIterator();
         while(_loc2_.hasNext())
         {
            _loc3_ = _loc2_.getNext();
            _loc4_ = _loc2_.getKey();
            _loc5_ = this._colorScheme.getPlacementZoneColor(_loc4_);
            _loc6_ = this._colorScheme.getPlacementZoneAlpha(_loc4_);
            for each(_loc7_ in _loc3_)
            {
               this.setZone(_loc7_,_loc5_,_loc6_);
            }
         }
         this.drawZones();
      }

      public function clearPlacementZones(param1:IMap) : void
      {
         var _loc3_:Array = null;
         var _loc4_:HexPoint = null;
         var _loc2_:IMapIterator = param1.getMapIterator();
         while(_loc2_.hasNext())
         {
            _loc3_ = _loc2_.getNext();
            for each(_loc4_ in _loc3_)
            {
               delete this._zones[_loc4_.toInt()];
            }
         }
         this.drawZones();
      }

      public function setGridReferenceDistancesColors(param1:GridModel, param2:HexPoint, param3:Number, param4:Number) : void
      {
         var _loc6_:CellModel = null;
         var _loc8_:Number = NaN;
         var _loc9_:Number = NaN;
         var _loc5_:IIterator = param1.getCellsIterator();
         while(_loc5_.hasNext())
         {
            _loc6_ = _loc5_.getNext();
            _loc8_ = param2.getDistance(_loc6_.position);
            if(_loc8_ <= param3)
            {
               this.setZone(_loc6_.position,this._colorScheme.safeZoneCellColor,this._colorScheme.safeZoneCellAlpha);
            }
            else if(_loc8_ <= param4)
            {
               _loc9_ = (_loc8_ - param3) / (param4 - param3);
               this.setZone(_loc6_.position,this._colorScheme.getRiskyZoneCellColor(_loc9_),this._colorScheme.getRiskyZoneCellAlpha(_loc9_));
            }
            else
            {
               this.setZone(_loc6_.position,this._colorScheme.forbiddenZoneCellColor,this._colorScheme.forbiddenZoneCellAlpha);
            }
         }
         this.drawZones();
      }

      public function clearGridReferenceDistancesColors(param1:GridModel) : void
      {
         this._zones = {};
         this.drawZones();
      }

      public function clearPassRangeOutline() : void
      {
         this._passRangeLayer.graphics.clear();
      }

      public function setPassRangeOutline(grid:GridModel, origin:HexPoint, maximum:Number) : void
      {
         this.clearPassRangeOutline();
         var directions:Array = [[1,0],[1,-1],[0,-1],[-1,0],[-1,1],[0,1]];
         var width:Number = CellSpriteView.CELL_WIDTH;
         var height:Number = CellSpriteView.CELL_HEIGHT;
         var corners:Array = [[0,-height/2],[width/2,-height/4],[width/2,height/4],
                              [0,height/2],[-width/2,height/4],[-width/2,-height/4]];
         this._passRangeLayer.graphics.lineStyle(2,0x000000,1);
         var cells:IIterator = grid.getCellsIterator();
         while(cells.hasNext())
         {
            var cell:CellModel = cells.getNext();
            if(origin.getDistance(cell.position) > maximum) continue;
            var center:Point2 = this._gridViewCoordConverter.viewPointFromGridPoint(cell.position);
            for(var edge:int = 0; edge < 6; edge++)
            {
               var neighbor:HexPoint = new HexPoint(cell.position.x+directions[edge][0],cell.position.y+directions[edge][1]);
               if(grid.hasCell(neighbor) && origin.getDistance(neighbor) <= maximum) continue;
               var from:Array = corners[(edge+1)%6];
               var to:Array = corners[(edge+2)%6];
               this._passRangeLayer.graphics.moveTo(center.x+from[0],center.y+from[1]);
               this._passRangeLayer.graphics.lineTo(center.x+to[0],center.y+to[1]);
            }
         }
      }

      private function init(param1:GridModel) : void
      {
         this._grid = param1;
         this.initLayers();
         this.initCells();
         this._orderPanel.visible = false;
         this._orderPanelLayer.addChild(this._orderPanel);
         this._targetSelector.visible = false;
         this._targetSelectorLayer.addChild(this._targetSelector);
         addChild(this._dragNDropper);
      }

      private function initLayers() : void
      {
         this._cellsLayer = new Sprite();
         this._cellsLayer.mouseChildren = false;
         // Cache the complete grid in browser runtimes: it never changes.
         this._cellsLayer.cacheAsBitmap = Capabilities.playerType == "PlugIn";
         this._passRangeLayer = new Sprite();
         this._passRangeLayer.mouseEnabled = false;
         this._passRangeLayer.mouseChildren = false;
         this._boufbowlersLayer = new Sprite();
         this._boufbowlersLayer.mouseEnabled = false;
         this._ballLayer = new Sprite();
         this._ballLayer.mouseEnabled = false;
         this._ballLayer.mouseChildren = false;
         this._directionArrowsLayer = new Sprite();
         this._directionArrowsLayer.mouseEnabled = false;
         this._directionArrowsLayer.mouseChildren = false;
         this._passArrowsLayer = new Sprite();
         this._passArrowsLayer.mouseEnabled = false;
         this._passArrowsLayer.mouseChildren = false;
         this._orderPanelLayer = new Sprite();
         this._orderPanelLayer.mouseEnabled = false;
         this._targetSelectorLayer = new Sprite();
         this._targetSelectorLayer.mouseEnabled = false;
         this._opponentArrowsLayer = new OpponentArrowsLayer();
         this._opponentArrowsLayer.visible = false;
         this._opponentArrowsLayer.mouseEnabled = false;
         this._opponentArrowsLayer.animated.cacheAsBitmap = true;
         this._opponentClassOrderIndicatorLayer = new Sprite();
         this._opponentClassOrderIndicatorLayer.visible = false;
         this._opponentClassOrderIndicatorLayer.mouseEnabled = false;
         this._zonesLayer = new Sprite();
         this._zonesLayer.mouseEnabled = false;
         this._zonesLayer.mouseChildren = false;
         addChild(this._zonesLayer);
         addChild(this._cellsLayer);
         addChild(this._passRangeLayer);
         addChild(this._boufbowlersLayer);
         addChild(this._ballLayer);
         addChild(this._directionArrowsLayer);
         addChild(this._passArrowsLayer);
         addChild(this._orderPanelLayer);
         addChild(this._targetSelectorLayer);
         addChild(this._opponentArrowsLayer);
         addChild(this._opponentClassOrderIndicatorLayer);
      }

      private function initCells() : void
      {
         var ground:Shape = new Shape();
         var outlines:Shape = new Shape();
         this._zonesShape = new Shape();
         this._highlight = newLight(0xffffff);
         this._blink = newLight(0xff0000);
         this._cellsLayer.addChild(ground);
         this._zonesLayer.addChild(this._zonesShape);
         this._zonesLayer.addChild(this._highlight);
         this._zonesLayer.addChild(this._blink);
         this._cellsLayer.addChild(outlines);
         var cells:IIterator = this._grid.getCellsIterator();
         while(cells.hasNext())
         {
            var center:Point2 = this._gridViewCoordConverter.viewPointFromGridPoint(CellModel(cells.getNext()).position);
            // Invisible, but it receives the clicks.
            ground.graphics.beginFill(0,0);
            drawCell(ground.graphics,center);
            ground.graphics.endFill();
            // One style for each cell: where two outlines touch, their opacities add up.
            var left:Number = center.x - 15;
            var top:Number = center.y - 17.3;
            outlines.graphics.lineStyle(1,this._colorScheme.cellStrokeColor,tinted(this._colorScheme.cellStrokeAlpha,248));
            outlines.graphics.moveTo(left,top + 26);
            outlines.graphics.lineTo(left,top + 8.65);
            outlines.graphics.lineTo(left + 15.05,top);
            outlines.graphics.lineTo(left + 30,top + 8.65);
            outlines.graphics.lineTo(left + 30,top + 26);
            outlines.graphics.lineTo(left + 15.05,top + 34.65);
            outlines.graphics.lineTo(left,top + 26);
         }
         outlines.cacheAsBitmap = !this._cellsLayer.cacheAsBitmap;
      }

      // Opacity of a shape which a ColorableZone tints: it adds 255 to the one of the
      // shape, before the sprite applies its own.
      private static function tinted(alpha:Number, shape:int) : Number
      {
         return Math.min(1,alpha * (shape + 255) / 255);
      }

      private static function drawCell(graphics:Graphics, center:Point2) : void
      {
         graphics.moveTo(center.x + 15,center.y - 8.6);
         graphics.lineTo(center.x + 15,center.y + 8.6);
         graphics.lineTo(center.x,center.y + 17.25);
         graphics.lineTo(center.x - 15,center.y + 8.6);
         graphics.lineTo(center.x - 15,center.y - 8.6);
         graphics.lineTo(center.x,center.y - 17.25);
         graphics.lineTo(center.x + 15,center.y - 8.6);
      }

      private function setZone(position:HexPoint, color:uint, opacity:Number) : void
      {
         if(opacity > 0) this._zones[position.toInt()] = [color,opacity];
         else delete this._zones[position.toInt()];
      }

      private function drawZones() : void
      {
         this._zonesShape.graphics.clear();
         var cells:IIterator = this._grid.getCellsIterator();
         while(cells.hasNext())
         {
            var position:HexPoint = CellModel(cells.getNext()).position;
            var zone:Array = this._zones[position.toInt()];
            if(zone == null) continue;
            this._zonesShape.graphics.beginFill(zone[0],tinted(zone[1],255));
            drawCell(this._zonesShape.graphics,this._gridViewCoordConverter.viewPointFromGridPoint(position));
            this._zonesShape.graphics.endFill();
         }
      }

      // Cell of which only a glow shows, inside its border.
      private static function newLight(color:uint) : Shape
      {
         var shape:Shape = new Shape();
         shape.graphics.beginFill(0xffff00,1);
         drawCell(shape.graphics,new Point2(0,0));
         shape.graphics.endFill();
         shape.filters = [new GlowFilter(color,1,5,5,10,1,true,true)];
         shape.visible = false;
         return shape;
      }

      private function light(shape:Shape, position:HexPoint) : void
      {
         shape.visible = position != null && this.hasCell(position);
         if(!shape.visible) return;
         var center:Point2 = this._gridViewCoordConverter.viewPointFromGridPoint(position);
         shape.x = center.x;
         shape.y = center.y;
      }
   }
}
