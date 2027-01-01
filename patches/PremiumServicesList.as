package com.ankamagames.boufbowl.ui.components.welcomepanel.premiumservices
{
   import com.ankamagames.boufbowl.ui.components.welcomepanel.boufbowlerslist.BoufbowlersList;
   import com.ankamagames.boufbowl.ui.components.welcomepanel.creditslist.CreditsIndicator;
   import com.ankamagames.xgaming.ui.components.Button;
   import com.ankamagames.xgaming.ui.components.FlashInstanceContainer;
   import flash.display.Sprite;
   import flash.events.MouseEvent;
   import flash.text.TextField;
   
   public class PremiumServicesList extends FlashInstanceContainer
   {
      
      public static const CUSTO_CLUB:String = "persoTeam";
      
      public static const PREDEF_CLUB:String = "predefTeam";
      
      private var _editTeamCallback:Function;
      
      private var _newTeamCallback:Function;
      
      private var _predefClubPanelSprite:Sprite;
      
      private var _custoClubPanelSprite:Sprite;
      
      private var _state:String;
      
      private var _boufbowlersListSprite:BoufbowlersList;
      
      private var _modifyBoufbowlerLabelSprite:Button;
      
      private var _modifyTeamCompositionLabelSprite:Button;
      
      private var _explainField:TextField;
      
      private var _custoBoxTitleField:TextField;
      
      private var _predefBoxTitleField:TextField;
      
      private var _custoCreateTeamCreditsIndicatorSprite:CreditsIndicator;
      
      private var _predefCreateTeamCreditsIndicatorSprite:CreditsIndicator;
      
      private var _custoModifyTeamLookCreditsIndicatorSprite:CreditsIndicator;
      
      private var _predefModifyTeamLookCreditsIndicatorSprite:CreditsIndicator;
      
      private var _custoModifyBoufbowlerCreditsIndicatorSprite:CreditsIndicator;
      
      private var _predefModifyBoufbowlerCreditsIndicatorSprite:CreditsIndicator;
      
      private var _custoModifyTeamCompositionCreditsIndicatorSprite:CreditsIndicator;
      
      private var _predefModifyTeamCompositionCreditsIndicatorSprite:CreditsIndicator;
      
      private var _custoEditTeamButtonSprite:Button;
      
      private var _predefEditTeamButtonSprite:Button;
      
      private var _custoNewTeamButtonSprite:Button;
      
      private var _predefNewTeamButtonSprite:Button;
      
      public function PremiumServicesList()
      {
         super();
         this.init();
      }
      
      public function set boxTitle(param1:String) : void
      {
         this._custoBoxTitleField.text = this._predefBoxTitleField.text = param1;
      }
      
      public function get boufbowlersList() : BoufbowlersList
      {
         return this._boufbowlersListSprite;
      }
      
      public function set explain(param1:String) : void
      {
         this._explainField.text = param1;
      }
      
      public function setTeamCreationCredits(param1:uint, param2:String) : void
      {
         this._custoCreateTeamCreditsIndicatorSprite.value = this._predefCreateTeamCreditsIndicatorSprite.value = param1;
         this._custoCreateTeamCreditsIndicatorSprite.setTooltip(param2);
         this._predefCreateTeamCreditsIndicatorSprite.setTooltip(param2);
      }
      
      public function setTeamLookCutomisationCredits(param1:uint, param2:String) : void
      {
         this._custoModifyTeamLookCreditsIndicatorSprite.value = this._predefModifyTeamLookCreditsIndicatorSprite.value = param1;
         this._custoModifyTeamLookCreditsIndicatorSprite.setTooltip(param2);
         this._predefModifyTeamLookCreditsIndicatorSprite.setTooltip(param2);
      }
      
      public function setTeamCompositionCredits(param1:uint, param2:String) : void
      {
         this._custoModifyTeamCompositionCreditsIndicatorSprite.value = this._predefModifyTeamCompositionCreditsIndicatorSprite.value = param1;
         this._custoModifyTeamCompositionCreditsIndicatorSprite.setTooltip(param2);
         this._predefModifyTeamCompositionCreditsIndicatorSprite.setTooltip(param2);
      }
      
      public function setEditTeamButtonLabel(param1:String, param2:String) : void
      {
         this._custoEditTeamButtonSprite.componentLabel = this._predefEditTeamButtonSprite.componentLabel = param1;
         this._custoEditTeamButtonSprite.setTooltip(param2);
         this._predefEditTeamButtonSprite.setTooltip(param2);
      }
      
      public function setCreateTeamButtonLabel(param1:String, param2:String) : void
      {
         this._custoNewTeamButtonSprite.componentLabel = this._predefNewTeamButtonSprite.componentLabel = param1;
         this._custoNewTeamButtonSprite.setTooltip(param2);
         this._predefNewTeamButtonSprite.setTooltip(param2);
      }
      
      public function setPremiumServiceEnabled(param1:Boolean) : void
      {
         this._custoEditTeamButtonSprite.visible = this._predefEditTeamButtonSprite.visible = this._custoNewTeamButtonSprite.visible = this._predefNewTeamButtonSprite.visible = param1;
      }
      
      public function setEditTeamCallback(param1:Function) : void
      {
         this._editTeamCallback = param1;
      }
      
      public function setNewTeamCallback(param1:Function) : void
      {
         this._newTeamCallback = param1;
      }
      
      public function setState(param1:String) : void
      {
         if(this._state == param1)
         {
            return;
         }
         this._state = param1;
         this._predefClubPanelSprite.visible = this._state == PREDEF_CLUB;
         this._custoClubPanelSprite.visible = this._state == CUSTO_CLUB;
      }
      
      override protected function initFlashInstances() : void
      {
         super.initFlashInstances();
         this._predefClubPanelSprite = getFlashInstance("predefClubPanelSprite",Sprite);
         this._custoClubPanelSprite = getFlashInstance("custoClubPanelSprite",Sprite);
         this._custoBoxTitleField = getFlashInstance("custoClubPanelSprite.boxTitleField",TextField);
         this._boufbowlersListSprite = getFlashInstance("custoClubPanelSprite.boufbowlersListSprite",BoufbowlersList);
         this._custoCreateTeamCreditsIndicatorSprite = getFlashInstance("custoClubPanelSprite.createTeamCreditsIndicatorSprite",CreditsIndicator);
         this._custoModifyTeamLookCreditsIndicatorSprite = getFlashInstance("custoClubPanelSprite.modifyTeamLookCreditsIndicatorSprite",CreditsIndicator);
         this._custoModifyBoufbowlerCreditsIndicatorSprite = getFlashInstance("custoClubPanelSprite.modifyBoufbowlerCreditsIndicatorSprite",CreditsIndicator);
         this._custoModifyTeamCompositionCreditsIndicatorSprite = getFlashInstance("custoClubPanelSprite.modifyTeamCompositionCreditsIndicatorSprite",CreditsIndicator);
         this._custoModifyBoufbowlerCreditsIndicatorSprite.visible = false;
         this._custoEditTeamButtonSprite = getFlashInstance("custoClubPanelSprite.editTeamButtonSprite",Button);
         this._custoNewTeamButtonSprite = getFlashInstance("custoClubPanelSprite.newTeamButtonSprite",Button);
         this._predefBoxTitleField = getFlashInstance("predefClubPanelSprite.boxTitleField",TextField);
         this._modifyBoufbowlerLabelSprite = getFlashInstance("predefClubPanelSprite.modifyBoufbowlerLabelSprite",Button);
         // One button edits a Boufbowler: the second icon and its two counters have no use.
         this._modifyBoufbowlerLabelSprite.visible = false;
         this._modifyTeamCompositionLabelSprite = getFlashInstance("predefClubPanelSprite.modifyTeamCompositionLabelSprite",Button);
         this._modifyTeamCompositionLabelSprite.compEnabled = false;
         this._explainField = getFlashInstance("predefClubPanelSprite.explainField",TextField);
         this._predefCreateTeamCreditsIndicatorSprite = getFlashInstance("predefClubPanelSprite.createTeamCreditsIndicatorSprite",CreditsIndicator);
         this._predefModifyTeamLookCreditsIndicatorSprite = getFlashInstance("predefClubPanelSprite.modifyTeamLookCreditsIndicatorSprite",CreditsIndicator);
         this._predefModifyBoufbowlerCreditsIndicatorSprite = getFlashInstance("predefClubPanelSprite.modifyBoufbowlerCreditsIndicatorSprite",CreditsIndicator);
         this._predefModifyTeamCompositionCreditsIndicatorSprite = getFlashInstance("predefClubPanelSprite.modifyTeamCompositionCreditsIndicatorSprite",CreditsIndicator);
         this._predefModifyBoufbowlerCreditsIndicatorSprite.visible = false;
         this._predefEditTeamButtonSprite = getFlashInstance("predefClubPanelSprite.editTeamButtonSprite",Button);
         this._predefNewTeamButtonSprite = getFlashInstance("predefClubPanelSprite.newTeamButtonSprite",Button);
      }
      
      private function init() : void
      {
         this._custoEditTeamButtonSprite.addEventListener(MouseEvent.CLICK,this.editTeamClickHandler,false,0,true);
         this._predefEditTeamButtonSprite.addEventListener(MouseEvent.CLICK,this.editTeamClickHandler,false,0,true);
         this._custoNewTeamButtonSprite.addEventListener(MouseEvent.CLICK,this.newTeamClickHandler,false,0,true);
         this._predefNewTeamButtonSprite.addEventListener(MouseEvent.CLICK,this.newTeamClickHandler,false,0,true);
      }
      
      private function editTeamClickHandler(param1:MouseEvent) : void
      {
         this._editTeamCallback();
      }
      
      private function newTeamClickHandler(param1:MouseEvent) : void
      {
         this._newTeamCallback();
      }
   }
}

