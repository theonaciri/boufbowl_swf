      private var benchmarkFrameTimes:Array = [];
      private var benchmarkFrameLast:int = 0;
      private var benchmarkRecording:Boolean = false;
      private var benchmarkCutsceneDone:Boolean = false;
      private var benchmarkMotion:Boolean = false;
      private var benchmarkMoved:Object = {};
      private var benchmarkMotionCount:int = 0;
      private var benchmarkInitialPositions:Object;

      private function benchmarkFrame(event:Event) : void
      {
         var now:int = getTimer();
         if(benchmarkFrameLast > 0) benchmarkFrameTimes.push(now-benchmarkFrameLast);
         benchmarkFrameLast = now;
         if(benchmarkMotion && benchmarkMotionCount < 10)
         {
            var positions:Object = benchmarkPositions();
            for(var id:String in positions)
            {
               var initial:Object = benchmarkInitialPositions[id];
               var current:Object = positions[id];
               if(!benchmarkMoved[id] && (initial.x != current.x || initial.y != current.y || initial.z != current.z))
               {
                  benchmarkMoved[id] = true;benchmarkMotionCount++;
               }
            }
         }
      }

      private function benchmarkSample(action:String) : Object
      {
         if(action == "start" || action == "motion")
         {
            benchmarkFrameTimes = [];benchmarkFrameLast = 0;benchmarkRecording = true;
            benchmarkMotion = action == "motion";benchmarkMoved = {};benchmarkMotionCount = 0;benchmarkInitialPositions = benchmarkPositions();
            addEventListener(Event.ENTER_FRAME,benchmarkFrame);
         }
         else if(action != "peek")
         {
            removeEventListener(Event.ENTER_FRAME,benchmarkFrame);benchmarkRecording = false;
         }
         return {movedActors:benchmarkMotionCount,positions:benchmarkPositions(),samples:benchmarkFrameTimes,target:stage.frameRate};
      }

      private function benchmarkPositions() : Object
      {
         var positions:Object = {};
         var scene:SceneController = SceneController.active;
         if(scene == null) return positions;
         var iterator:IIterator = scene.model.boufbowlers().getIterator();
         while(iterator.hasNext())
         {
            var id:Int64 = iterator.getNext();
            var point:Point3 = scene.model.getBoufbowler(id).position;
            positions[id.toString()] = {x:point.x,y:point.y,z:point.z};
         }
         return positions;
      }

      private function benchmarkState() : Object
      {
         var views:Array = [];
         var pending:Array = [stage];
         var gridCached:Object = null;
         while(pending.length > 0)
         {
            var object:DisplayObject = pending.pop();
            var name:String = getQualifiedClassName(object);
            if((name.indexOf("MatchCreationView") >= 0 || name.indexOf("MatchmakingView") >= 0 || name.indexOf("WelcomeView") >= 0) || name.indexOf("FieldView") >= 0 || name.indexOf("ResolutionView") >= 0)
               views.push(name);
            if(name.indexOf("::FieldView") >= 0) gridCached = Object(object).cellsLayer.cacheAsBitmap;
            var container:DisplayObjectContainer = object as DisplayObjectContainer;
            if(container != null) for(var i:int=0;i<container.numChildren;i++) pending.push(container.getChildAt(i));
         }
         var scene:SceneController = SceneController.active;
         var actors:int = 0;
         if(scene != null)
         {
            var actorIterator:IIterator = scene.model.boufbowlers().getIterator();
            while(actorIterator.hasNext()) { actorIterator.getNext();actors++; }
         }
         return {views:views,actors:actors,
            gridCached:gridCached,phase:measurementPhase,cutsceneDone:benchmarkCutsceneDone};
      }

      private function benchmarkCutscene(key:String) : void
      {
         var allowed:Array = ["Illustration_Terre_Terre","Illustration_lancer","Illustration_reception_ok_Air"];
         if(allowed.indexOf(key) < 0) throw new Error("Unknown benchmark cutscene");
         var scene:SceneController = SceneController.active;
         if(scene == null) throw new Error("3D scene is not ready");
         scene.pauseGame(0);
         var ids:ArrayList = new ArrayList();
         ids.addItem(new Int64(11,0));ids.addItem(new Int64(21,0));
         benchmarkCutsceneDone = false;
         scene.uiController.playCutScene(scene.updateRealTime,key,true,ids,new Int64(11,0),false,scene,
            function():void { benchmarkCutsceneDone = true; });
      }

      // Rendering cost of the display list: heavy subtrees, blend modes, filters and masks.
      private function benchmarkInspect(threshold:int = 60) : Array
      {
         var rows:Array = [];
         benchmarkWalk(stage,"",0,threshold,rows);
         return rows;
      }

      private function benchmarkWalk(object:DisplayObject, path:String, depth:int, threshold:int, rows:Array) : int
      {
         if(object == null || !object.visible || object.alpha == 0) return 0;
         var name:String = getQualifiedClassName(object).split("::").pop();
         path += "/" + name;
         var leaves:int = 0;
         var container:DisplayObjectContainer = object as DisplayObjectContainer;
         var index:int = rows.length;
         rows.push(null);
         if(container != null)
            for(var i:int = 0; i < container.numChildren; i++) leaves += benchmarkWalk(container.getChildAt(i),path,depth+1,threshold,rows);
         else leaves = 1;
         var filters:int = object.filters == null ? 0 : object.filters.length;
         var special:Boolean = object.blendMode != "normal" || filters > 0 || object.cacheAsBitmap || object.mask != null;
         if(special || leaves >= threshold)
         {
            var box:Object = object.getBounds(stage);
            rows[index] = {path:path,depth:depth,leaves:leaves,blend:object.blendMode,filters:filters,cached:object.cacheAsBitmap,
               masked:object.mask != null,alpha:object.alpha,box:[int(box.x),int(box.y),int(box.width),int(box.height)]};
         }
         return leaves;
      }

      // Ruffle visits every object several times per frame, hidden ones included.
      private function benchmarkTree(threshold:int = 200) : Array
      {
         var rows:Array = [];
         benchmarkCount(stage,"",true,threshold,rows);
         return rows;
      }

      private function benchmarkCount(object:DisplayObject, path:String, shown:Boolean, threshold:int, rows:Array) : int
      {
         if(object == null) return 0;
         path += "/" + getQualifiedClassName(object).split("::").pop();
         shown = shown && object.visible && object.alpha > 0;
         var index:int = rows.length;
         rows.push(null);
         var count:int = 1;
         var container:DisplayObjectContainer = object as DisplayObjectContainer;
         if(container != null)
            for(var i:int = 0; i < container.numChildren; i++) count += benchmarkCount(container.getChildAt(i),path,shown,threshold,rows);
         if(count >= threshold) rows[index] = {path:path,objects:count,shown:shown};
         else rows.length = index;
         return count;
      }

      // Try a change on every object of one class: hide, show, cache, uncache,
      // remove, or send it a mouse event such as "click".
      private function benchmarkTune(name:String, action:String) : int
      {
         return benchmarkEach(stage,name,action);
      }

      private function benchmarkEach(object:DisplayObject, name:String, action:String) : int
      {
         var count:int = 0;
         if(object == null) return 0;
         if(getQualifiedClassName(object).split("::").pop() == name)
         {
            count++;
            if(action == "hide" || action == "show") object.visible = action == "show";
            else if(action == "cache" || action == "uncache") object.cacheAsBitmap = action == "cache";
            else if(action == "remove") { if(object.parent != null) object.parent.removeChild(object); return count; }
            else object.dispatchEvent(new MouseEvent(action,true));
         }
         var container:DisplayObjectContainer = object as DisplayObjectContainer;
         if(container != null)
            for(var i:int = 0; i < container.numChildren; i++) count += benchmarkEach(container.getChildAt(i),name,action);
         return count;
      }
