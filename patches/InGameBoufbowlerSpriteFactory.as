package com.ankamagames.boufbowl.client.match.view
{
   import as3.collections.IMap;
   import as3.collections.Map;
   import as3.collections.iterators.IIterator;
   import com.ankamagames.boufbowl.client.match.strategic.model.IBoufbowlerInMatchModel;
   import com.ankamagames.boufbowl.client.match.strategic.model.IBoufbowlerModel;
   import com.ankamagames.boufbowl.protocol.BoufbowlerClass;
   import com.ankamagames.boufbowl.resolution.display.animation.BoufbowlerSprite;
   import com.ankamagames.boufbowl.resolution.display.animation.IBoufbowlerSprite;
   
   public class InGameBoufbowlerSpriteFactory implements IBoufbowlerSpriteFactory
   {
      
      private var _boufbowlersSprite:IMap = new Map();
      
      public function InGameBoufbowlerSpriteFactory()
      {
         super();
      }
      
      public function getBoufbowler(param1:IBoufbowlerModel, param2:String = null) : IBoufbowlerSprite
      {
         if(this._boufbowlersSprite.hasKey(param1))
         {
            return this._boufbowlersSprite.getItem(param1);
         }
         var sprite:BoufbowlerSprite = new BoufbowlerSprite(this.skinClass(param1),param1.gender,param1.isUniqueCharacter ? uint(param1.uniqueCharacter) : 0,param1.hairColor,param1.eyeColor,param1.skinColor,param1.teamColor,param2);
         this._boufbowlersSprite.addItem(param1,sprite);
         return sprite;
      }
      
      // The two other masks of the Zobal follow his class. A player who comes back
      // during a match finds him with the mask he wears.
      private function skinClass(player:IBoufbowlerModel) : int
      {
         var actor:IBoufbowlerInMatchModel = player as IBoufbowlerInMatchModel;
         if(actor == null || actor.boufbowlerClass != BoufbowlerClass.ZOBAL || actor.currentZobalMask < 1) return player.boufbowlerClass;
         return BoufbowlerClass.ZOBAL + actor.currentZobalMask - 1;
      }
      
      public function clear() : void
      {
         var _loc2_:IBoufbowlerSprite = null;
         var _loc1_:IIterator = this._boufbowlersSprite.getIterator();
         while(_loc1_.hasNext())
         {
            _loc2_ = _loc1_.getNext();
            _loc2_.release();
         }
         this._boufbowlersSprite.clear();
      }
   }
}
