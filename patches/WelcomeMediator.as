package com.ankamagames.boufbowl.client.matchmaking.view
{
   import com.ankamagames.boufbowl.client.application.BoufbowlViews;
   import com.ankamagames.boufbowl.client.application.mediator.BoufbowlMediator;
   import com.ankamagames.boufbowl.client.application.sound.event.InterfaceSoundEvents;
   import com.ankamagames.boufbowl.client.club.model.ClubInformation;
   import com.ankamagames.boufbowl.client.club.model.ClubModel;
   import com.ankamagames.boufbowl.client.facebook.event.FacebookConnectEvent;
   import com.ankamagames.boufbowl.client.facebook.event.FacebookStatusChangeEvent;
   import com.ankamagames.boufbowl.client.facebook.model.IFacebookModel;
   import com.ankamagames.boufbowl.client.ladder.event.DisplayLadderRequestEvent;
   import com.ankamagames.boufbowl.client.ladder.event.RankingUpdatedEvent;
   import com.ankamagames.boufbowl.client.matchmaking.event.DisplayMatchCreationTypeEvent;
   import com.ankamagames.boufbowl.client.matchmaking.model.MatchCreationType;
   import com.ankamagames.boufbowl.client.premiumservice.common.event.PremiumContentEvent;
   import com.ankamagames.boufbowl.client.premiumservice.common.model.PremiumContentModel;
   import com.ankamagames.xgaming.utils.i18n.ITranslator;
   import com.ankamagames.xgaming.utils.injection.module.event.DisplayViewEvent;
   import flash.display.Stage;
   import flash.events.Event;
   import flash.events.MouseEvent;
   
   public class WelcomeMediator extends BoufbowlMediator
   {
      
      public static const LADDER_CLICKED:String = "com.ankamagames.boufbowl.client.matchmaking.view.WelcomeMediator.LADDER_CLICKED";
      
      private var _view:WelcomeView;
      
      private var _translator:ITranslator;
      
      private var _club:ClubModel;
      
      private var _shownClub:ClubInformation;
      
      private var _stage:Stage;
      
      public function WelcomeMediator(param1:WelcomeView, param2:ITranslator, param3:ClubModel, param4:PremiumContentModel, param5:IFacebookModel)
      {
         super();
         this._view = param1;
         this._translator = param2;
         this._club = param3;
         this.init(param3,param4,param5);
      }
      
      override public function onRegister() : void
      {
         super.onRegister();
         // This page opens before the server sends the team of a returning player.
         this._stage = this._view.stage;
         this._stage.addEventListener("restorationMatchmakingUpdated",this.clubUpdatedHandler,false,0,true);
         addModuleListener(PremiumContentModel.CUSTOMISATION_CREDITS_UPDATED,this.creditsUpdatedHandler);
         addModuleListener(FacebookStatusChangeEvent.CONNECTED,this.facebookConnectedHandler);
         addModuleListener(FacebookStatusChangeEvent.DISCONNECTED,this.facebookDisconnectedHandler);
         addModuleListener(RankingUpdatedEvent.RANKING_UPDATED,this.rankingUpdatedHandler);
         addViewListener(WelcomeView.CUSTOMISATION_CLICKED,dispatch);
         addViewListener(FacebookConnectEvent.CONNECT,dispatchToModules);
         eventMap.mapListener(this._view.playButton,MouseEvent.CLICK,this.playButtonClickHandler);
         eventMap.mapListener(this._view.standardTutoButton,MouseEvent.CLICK,this.standardTutoButtonClickHandler);
         eventMap.mapListener(this._view.tournamentButton,MouseEvent.CLICK,this.tournamentButtonClickHandler);
         eventMap.mapListener(this._view.ladderButton,MouseEvent.CLICK,this.ladderButtonClickHandler);
      }
      
      override public function onRemove() : void
      {
         this._stage.removeEventListener("restorationMatchmakingUpdated",this.clubUpdatedHandler);
         super.onRemove();
      }
      
      private function clubUpdatedHandler(param1:Event) : void
      {
         if(this._club.clubInformation != this._shownClub)
         {
            this.showClub();
         }
      }
      
      private function showClub() : void
      {
         this._shownClub = this._club.clubInformation;
         this._view.updateClub(this._club.clubInformation,this._club.boufbowlers,this._club.isPredefinedClub);
      }
      
      private function rankingUpdatedHandler(param1:RankingUpdatedEvent) : void
      {
         this._view.updateRanking(param1.rankingInformation);
      }
      
      private function init(param1:ClubModel, param2:PremiumContentModel, param3:IFacebookModel) : void
      {
         this.showClub();
         this._view.updateCredits(param2);
         this._view.facebookConnected = param3.connected;
      }
      
      private function creditsUpdatedHandler(param1:PremiumContentEvent) : void
      {
         this._view.updateCredits(param1.premiumContent);
      }
      
      private function facebookConnectedHandler(param1:FacebookStatusChangeEvent) : void
      {
         this._view.facebookConnected = true;
      }
      
      private function facebookDisconnectedHandler(param1:FacebookStatusChangeEvent) : void
      {
         this._view.facebookConnected = false;
      }
      
      private function playButtonClickHandler(param1:Event) : void
      {
         playSound(InterfaceSoundEvents.WELCOMEPANEL_PLAYBUTTON_CLICKED);
         dispatchToModules(new DisplayMatchCreationTypeEvent(MatchCreationType.RANDOM));
      }
      
      private function standardTutoButtonClickHandler(param1:MouseEvent) : void
      {
         playSound(InterfaceSoundEvents.LOGIN_TUTOBUTTON_CLICKED);
         dispatchToModules(new DisplayViewEvent(BoufbowlViews.TUTORIAL));
      }
      
      private function tournamentButtonClickHandler(param1:MouseEvent) : void
      {
         playSound(InterfaceSoundEvents.LOGIN_TUTOBUTTON_CLICKED);
         dispatchToModules(new DisplayMatchCreationTypeEvent(MatchCreationType.TOURNAMENT));
      }
      
      private function ladderButtonClickHandler(param1:MouseEvent) : void
      {
         playSound(InterfaceSoundEvents.LOGIN_TUTOBUTTON_CLICKED);
         dispatchToModules(new DisplayLadderRequestEvent());
      }
   }
}

