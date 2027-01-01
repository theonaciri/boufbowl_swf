package com.ankamagames.boufbowl.client.club.view
{
   import as3.collections.ArrayList;
   import as3.collections.IArrayList;
   import as3.collections.IMap;
   import as3.collections.Map;
   import com.ankamagames.boufbowl.client.application.event.BoufbowlerClickedEvent;
   import com.ankamagames.boufbowl.client.boufbowler.BoufbowlerTooltipBuilder;
   import com.ankamagames.boufbowl.client.match.strategic.model.IBoufbowlerModel;
   import com.ankamagames.boufbowl.config.IBoufbowlConfig;
   import com.ankamagames.boufbowl.resolution.display.animation.BoufbowlerColorIndex;
   import com.ankamagames.boufbowl.resolution.display.cutscene.illustration.BoufbowlerIllustration;
   import com.ankamagames.xgaming.ui.event.ShowTooltipEvent;
   import com.ankamagames.xgaming.utils.collections.Collections;
   import com.ankamagames.xgaming.utils.display.DisplayListUtils;
   import com.ankamagames.xgaming.utils.i18n.ITranslator;
   import com.ankamagames.xgaming.utils.load.SwfRegistry;
   import com.netease.protobuf.Int64;
   import flash.display.Sprite;
   import flash.events.MouseEvent;
   import flash.filters.GlowFilter;
   
   public class BaseIllustrationView extends Sprite
   {
      
      public static const BOUFBOWLER_CLICKED:String = "com.ankamagames.boufbowl.client.club.view.BaseIllustrationView.BOUFBOWLER_CLICKED";
      
      private var _tooltipBuilder:BoufbowlerTooltipBuilder;
      
      private var _swfRegistry:SwfRegistry;
      
      private var _config:IBoufbowlConfig;
      
      private var _translator:ITranslator;
      
      private var _tooltipEnabled:Boolean;
      
      private var _clickEnabled:Boolean;
      
      private var _boufbowlerSprites:IMap;
      
      private var _boufbowlerIds:IMap;
      
      private var _boufbowlersTooltip:IMap;
      
      public function BaseIllustrationView(param1:SwfRegistry, param2:IBoufbowlConfig, param3:ITranslator, param4:Boolean, param5:Boolean, param6:BoufbowlerTooltipBuilder)
      {
         super();
         this._swfRegistry = param1;
         this._config = param2;
         this._translator = param3;
         this._tooltipEnabled = param4;
         this._clickEnabled = param5;
         this._tooltipBuilder = param6;
      }
      
      public function highlightBoufbowler(param1:Int64) : void
      {
         var _loc2_:Sprite = Collections.getItem(this._boufbowlerSprites,param1);
         _loc2_.filters = [new GlowFilter()];
      }
      
      protected function internalUpdate(param1:Array, param2:String) : void
      {
         DisplayListUtils.removeAllChildren(this);
         var _loc3_:BoufbowlerIllustration = BoufbowlerIllustration(this._swfRegistry.instanciate(this._config.cutscenesBoufbowlerRepositoryFile,param2));
         _loc3_.initFrom(this.buildBoufbowlers(param1),null);
         this.computeInternalLists(param1,_loc3_);
         addChild(_loc3_);
      }
      
      private function buildBoufbowlers(param1:Array) : IArrayList
      {
         var _loc3_:IBoufbowlerModel = null;
         var _loc2_:IArrayList = new ArrayList();
         for each(_loc3_ in param1)
         {
            _loc2_.addItem(this.clubSelectionBoufbowlerSprite(_loc3_));
         }
         return _loc2_;
      }
      
      private function computeInternalLists(param1:Array, param2:BoufbowlerIllustration) : void
      {
         var _loc4_:IBoufbowlerModel = null;
         var _loc5_:Sprite = null;
         var _loc6_:String = null;
         this._boufbowlerSprites = new Map();
         this._boufbowlerIds = new Map();
         this._boufbowlersTooltip = new Map();
         var _loc3_:uint = 1;
         for each(_loc4_ in param1)
         {
            _loc5_ = Sprite(param2["cig_" + _loc3_]);
            this._boufbowlerSprites.addItem(_loc4_.id,_loc5_);
            this._boufbowlerIds.addItem(_loc5_,_loc4_.id);
            if(this._tooltipEnabled)
            {
               _loc6_ = this.getTooltip(_loc4_);
               if(_loc6_.length != 0)
               {
                  this._boufbowlersTooltip.addItem(_loc5_,_loc6_);
                  _loc5_.addEventListener(MouseEvent.ROLL_OVER,this.boufbowlerRollOverHandler,false,0,true);
               }
            }
            if(this._clickEnabled)
            {
               // The hand only shows on a sprite in button mode; keep the players out of Tab order.
               _loc5_.buttonMode = true;
               _loc5_.tabEnabled = false;
               _loc5_.useHandCursor = true;
               _loc5_.addEventListener(MouseEvent.CLICK,this.boufbowlerClickHandler,false,0,true);
            }
            _loc3_++;
         }
      }
      
      private function clubSelectionBoufbowlerSprite(param1:IBoufbowlerModel) : ClubIllustrationBoufbowlerSprite
      {
         var _loc2_:IMap = new Map();
         _loc2_.addItem(BoufbowlerColorIndex.HAIR,param1.hairColor);
         _loc2_.addItem(BoufbowlerColorIndex.EYES,param1.eyeColor);
         _loc2_.addItem(BoufbowlerColorIndex.SKIN,param1.skinColor);
         _loc2_.addItem(BoufbowlerColorIndex.SHIRT,param1.teamColor);
         _loc2_.addItem(BoufbowlerColorIndex.TROUSER,param1.teamColor);
         return new ClubIllustrationBoufbowlerSprite(param1.boufbowlerClass,param1.gender,param1.isUniqueCharacter ? uint(param1.uniqueCharacter) : 0,_loc2_);
      }
      
      private function getTooltip(param1:IBoufbowlerModel) : String
      {
         return this._tooltipBuilder.buildCompleteBoufbowlerTooltip(param1);
      }
      
      private function boufbowlerRollOverHandler(param1:MouseEvent) : void
      {
         var _loc2_:Sprite = Sprite(param1.currentTarget);
         var _loc3_:String = this._boufbowlersTooltip.getItem(_loc2_);
         dispatchEvent(new ShowTooltipEvent(_loc2_,_loc3_,null));
      }
      
      private function boufbowlerClickHandler(param1:MouseEvent) : void
      {
         var _loc2_:Sprite = Sprite(param1.currentTarget);
         var _loc3_:Int64 = this._boufbowlerIds.getItem(_loc2_);
         dispatchEvent(new BoufbowlerClickedEvent(BOUFBOWLER_CLICKED,_loc3_));
      }
   }
}

