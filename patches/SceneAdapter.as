package com.ankamagames.boufbowl.resolution.display.scene
{
   import as3.collections.IList;
   import as3.collections.LinkedList;
   import as3.collections.iterators.IIterator;
   import away3d.containers.ObjectContainer3D;
   import away3d.core.base.Mesh;
   import away3d.core.base.Object3D;
   import away3d.loaders.data.MaterialData;
   import away3d.loaders.utils.MaterialLibrary;
   import away3d.materials.BitmapMaterial;
   import away3d.sprites.MovieClipSprite;
   import away3d.sprites.SpriteAlign;
   import com.ankamagames.xgaming.utils.logging.LoggerFactory;
   import com.reider.log4AS3.ILogger;
   import flash.display.Bitmap;
   import flash.display.Sprite;
   
   public class SceneAdapter implements ISceneAdapter
   {
      
      public static const NODE_ENVIRONMENT:String = "node-environment";
      
      public static const NODE_TERRAIN:String = "node-terrain";
      
      public static const NODE_GROUND:String = "node-ground";
      
      public static const NODE_FURNITURE:String = "node-furniture";
      
      public static const NODE_SCENERY:String = "node-scenery";
      
      private var _logger:ILogger = LoggerFactory.getLogger(SceneAdapter);
      
      public function SceneAdapter()
      {
         super();
      }
      
      public function arrangeMaterialLibrary(param1:MaterialLibrary) : void
      {
         var _loc2_:Object = null;
         var _loc3_:MaterialData = null;
         var _loc4_:BitmapMaterial = null;
         for(_loc2_ in param1)
         {
            _loc3_ = param1[_loc2_] as MaterialData;
            if(_loc3_)
            {
               if(_loc3_.material is BitmapMaterial)
               {
                  _loc4_ = BitmapMaterial(_loc3_.material);
                  _loc4_.smooth = true;
                  if(_loc3_.name.indexOf("repeat-") == 0)
                  {
                     _loc4_.repeat = true;
                  }
               }
            }
         }
      }
      
      public function distributeToLayers(param1:SceneView, param2:ObjectContainer3D) : void
      {
         var _loc6_:Object3D = null;
         var _loc7_:ObjectContainer3D = null;
         var _loc3_:IList = new LinkedList();
         var _loc4_:int = 0;
         while(_loc4_ < param2.children.length)
         {
            _loc3_.addItem(param2.children[_loc4_]);
            _loc4_++;
         }
         var _loc5_:IIterator = _loc3_.getIterator();
         while(_loc5_.hasNext())
         {
            _loc6_ = _loc5_.getNext();
            if(_loc6_ != null)
            {
               _loc7_ = _loc6_ as ObjectContainer3D;
               if(_loc7_ == null)
               {
                  param1.furnitures.addChild(_loc6_);
                  this._logger.warn("The root child is not a group, adding to furnitures layer");
               }
               else if(_loc7_.name.indexOf(NODE_ENVIRONMENT) == 0)
               {
                  this.addGroupToLayer(param1.environment,_loc7_);
               }
               else if(_loc7_.name.indexOf(NODE_TERRAIN) == 0)
               {
                  this.addGroupToLayer(param1.terrain,_loc7_);
               }
               else if(_loc7_.name.indexOf(NODE_GROUND) == 0)
               {
                  this.addGroupToLayer(param1.ground,_loc7_);
               }
               else if(_loc7_.name.indexOf(NODE_FURNITURE) == 0)
               {
                  this.addGroupToLayer(param1.furnitures,_loc7_);
               }
               else if(_loc7_.name.indexOf(NODE_SCENERY) == 0)
               {
                  this.addGroupToLayer(param1.scenery,_loc7_);
               }
               else
               {
                  this.addGroupToLayer(param1.furnitures,_loc7_);
                  this._logger.warn("The root group is unknown, adding to furnitures layer");
               }
            }
         }
      }
      
      private function addGroupToLayer(param1:ObjectContainer3D, param2:ObjectContainer3D) : void
      {
         var _loc7_:Object3D = null;
         var _loc8_:MovieClipSprite = null;
         var _loc3_:IList = new LinkedList();
         var _loc4_:int = 0;
         while(_loc4_ < param2.children.length)
         {
            _loc3_.addItem(param2.children[_loc4_]);
            _loc4_++;
         }
         var _loc5_:ObjectContainer3D = new ObjectContainer3D();
         _loc5_.transform = param2.transform;
         _loc5_.pivotPoint = param2.pivotPoint;
         _loc5_.name = param2.name;
         var _loc6_:IIterator = _loc3_.getIterator();
         while(_loc6_.hasNext())
         {
            _loc7_ = _loc6_.getNext();
            if(_loc7_ != null)
            {
               if(_loc7_.name.indexOf("node-bb") == 0 && _loc7_ is Mesh)
               {
                  _loc8_ = this.meshToSprite(Mesh(_loc7_));
                  if(_loc8_ != null)
                  {
                     _loc5_.addSprite(_loc8_);
                  }
               }
               else
               {
                  _loc5_.addChild(_loc7_);
               }
            }
         }
         param1.addChild(_loc5_);
      }
      
      // A scenery mesh named node-bb* always faces the camera, like a player.
      private function meshToSprite(mesh:Mesh) : MovieClipSprite
      {
         if(mesh.faces.length == 0)
         {
            return null;
         }
         var material:BitmapMaterial = mesh.faces[0].material as BitmapMaterial;
         if(material == null)
         {
            return null;
         }
         // Away3D centres a sprite with the size it had in the previous frame, so
         // a tree stands beside its place until the camera moves. A picture centred
         // on its own origin needs no such offset.
         var picture:Bitmap = new Bitmap(material.bitmap,"auto",true);
         picture.x = -material.bitmap.width / 2;
         picture.y = -material.bitmap.height / 2;
         var holder:Sprite = new Sprite();
         holder.addChild(picture);
         var sprite:MovieClipSprite = new MovieClipSprite(holder,SpriteAlign.TOP_LEFT);
         sprite.distanceScaling = true;
         sprite.x = mesh.x;
         sprite.y = mesh.y;
         sprite.z = mesh.z;
         sprite.scaling = mesh.objectDepth / material.bitmap.height;
         return sprite;
      }
   }
}
