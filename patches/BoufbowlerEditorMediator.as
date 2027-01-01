package com.ankamagames.boufbowl.client.premiumservice.boufbowlercustomisation.view
{
   import com.ankamagames.boufbowl.client.application.event.BoufbowlerClickedEvent;
   import com.ankamagames.boufbowl.client.application.mediator.BoufbowlMediator;
   import com.ankamagames.boufbowl.client.application.messagebox.event.MessageBoxEvent;
   import com.ankamagames.boufbowl.client.application.sound.event.InterfaceSoundEvents;
   import com.ankamagames.boufbowl.client.club.view.BaseIllustrationView;
   import com.ankamagames.boufbowl.client.i18n.LangConstants;
   import com.ankamagames.boufbowl.client.premiumservice.boufbowlercustomisation.event.BoufbowlerEditionEvent;
   import com.ankamagames.boufbowl.client.premiumservice.boufbowlercustomisation.event.BoufbowlerSelectorClassSelectedEvent;
   import com.ankamagames.boufbowl.client.premiumservice.boufbowlercustomisation.model.BoufbowlerEditionModel;
   import com.ankamagames.boufbowl.client.premiumservice.boufbowlercustomisation.module.controller.BoufbowlerSelectorClassSelectedCommand;
   import com.ankamagames.boufbowl.client.premiumservice.clubcustomisation.controller.datavalidation.ClubDataValidator;
   import com.ankamagames.boufbowl.client.premiumservice.clubcustomisation.controller.datavalidation.ValidationResult;
   import com.ankamagames.xgaming.utils.i18n.ITranslator;
   import flash.events.Event;
   import flash.events.MouseEvent;
   
   public class BoufbowlerEditorMediator extends BoufbowlMediator
   {
      
      public static const PREV_ANIMATION:String = "com.ankamagames.boufbowl.client.premiumservice.view.boufbowler.BoufbowlerEditorMediator.PREV_ANIMATION";
      
      public static const NEXT_ANIMATION:String = "com.ankamagames.boufbowl.client.premiumservice.view.boufbowler.BoufbowlerEditorMediator.NEXT_ANIMATION";
      
      public static const OK_CLICKED:String = "com.ankamagames.boufbowl.client.premiumservice.view.boufbowler.BoufbowlerEditorMediator.CUSTOMISATION_VALIDATION";
      
      private var _view:BoufbowlerEditorView;
      
      private var _boufbowlerEdition:BoufbowlerEditionModel;
      
      private var _clubDataValidator:ClubDataValidator;
      
      private var _translator:ITranslator;
      
      public function BoufbowlerEditorMediator(param1:BoufbowlerEditorView, param2:BoufbowlerEditionModel, param3:ClubDataValidator, param4:ITranslator)
      {
         super();
         this._view = param1;
         this._boufbowlerEdition = param2;
         this._clubDataValidator = param3;
         this._translator = param4;
         this.init(param2);
      }
      
      override public function onRegister() : void
      {
         super.onRegister();
         addContextListener(BoufbowlerEditionModel.NAME_UPDATED,this.boufbowlerEditionNameUpdated);
         addContextListener(BoufbowlerEditionModel.ATTRIBUTES_UPDATED,this.boufbowlerEditionAttributesUpdated);
         addContextListener(BoufbowlerEditionModel.COLORS_UPDATED,this.boufbowlerEditionColorsUpdated);
         addContextListener(BoufbowlerEditionModel.ANIMATION_UPDATED,this.boufbowlerEditionAnimationUpdated);
         addContextListener(BoufbowlerEditionModel.BOUFBOWLERS_LIST_CHANGED,this.boufbowlersAvailabilityChangedHandler);
         addContextListener(BoufbowlerEditionModel.APPLICABLE_PALETTES_CHANGED,this.applicablePalettesChangedHandler);
         addContextListener(BoufbowlerEditionModel.SELECTED_PALETTE_CHANGED,this.selectedPaletteChangedHandler);
         addContextListener(BoufbowlerSelectorClassSelectedCommand.CLASS_SELECTED,this.boufbowlerSelectorClassSelectedHandler);
         addViewListener(BoufbowlerEditorView.CANCEL_CLICKED,dispatch);
         addViewListener(BoufbowlerEditorView.NAME_CHANGED,dispatch);
         addViewListener(BoufbowlerEditorView.SELECTED_PALETTE_CHANGED,dispatch);
         addViewListener(BoufbowlerEditorView.SELECTED_COLOR_CHANGED,dispatch);
         addViewListener(BoufbowlerEditorView.CLASS_SELECTED,dispatch);
         addViewListener(BoufbowlerEditorView.SKIN_SELECTED,dispatch);
         eventMap.mapListener(this._view.prevFieldPostureButton,MouseEvent.CLICK,this.prevFieldPostureClickHandler);
         eventMap.mapListener(this._view.nextFieldPostureButton,MouseEvent.CLICK,this.nextFieldPostureClickHandler);
         eventMap.mapListener(this._view.validateButton,MouseEvent.CLICK,this.validationClickHandler);
         eventMap.mapListener(this._view.clubIllustration,BaseIllustrationView.BOUFBOWLER_CLICKED,this.teammateClickHandler);
      }
      
      private function init(param1:BoufbowlerEditionModel) : void
      {
         this._view.updateName(param1.customizedBoufbowler,param1.customizedClub);
         this._view.updateAttributes(param1.customizedBoufbowler,param1.customizedClub);
         this._view.updateAnimation(param1.currentAnimation,param1.customizedBoufbowler);
         this._view.initClassSelectorTooltips(param1.boufbowlerBySkinId);
         this._view.updateBoufbowlerSelector(param1.boufbowlerBySkinId,param1.uniqueCharactersInClub,param1.classChangeAllowed,param1.customizedBoufbowler,param1.customizedBoufbowler.boufbowlerClass);
         this._view.setApplicablePalettes(param1.applicablePalettes);
         this._view.updatePalette(param1.currentPalette);
         this._view.updateColors(param1.hairColorId,param1.skinColorId,param1.eyeColorId,param1.customizedBoufbowler,param1.customizedClub);
      }
      
      private function boufbowlerEditionNameUpdated(param1:BoufbowlerEditionEvent) : void
      {
         this._view.updateName(param1.boufbowlerEdition.customizedBoufbowler,param1.boufbowlerEdition.customizedClub);
      }
      
      private function boufbowlerEditionAttributesUpdated(param1:BoufbowlerEditionEvent) : void
      {
         this._view.updateAttributes(param1.boufbowlerEdition.customizedBoufbowler,param1.boufbowlerEdition.customizedClub);
      }
      
      private function boufbowlerEditionColorsUpdated(param1:BoufbowlerEditionEvent) : void
      {
         this._view.updateColors(param1.boufbowlerEdition.hairColorId,param1.boufbowlerEdition.skinColorId,param1.boufbowlerEdition.eyeColorId,param1.boufbowlerEdition.customizedBoufbowler,param1.boufbowlerEdition.customizedClub);
      }
      
      private function boufbowlerSelectorClassSelectedHandler(param1:BoufbowlerSelectorClassSelectedEvent) : void
      {
         this._view.updateBoufbowlerSelector(param1.boufbowlerEdition.boufbowlerBySkinId,param1.boufbowlerEdition.uniqueCharactersInClub,param1.boufbowlerEdition.classChangeAllowed,param1.boufbowlerEdition.customizedBoufbowler,param1.boufbowlerClass);
      }
      
      private function boufbowlerEditionAnimationUpdated(param1:BoufbowlerEditionEvent) : void
      {
         this._view.updateAnimation(param1.boufbowlerEdition.currentAnimation,param1.boufbowlerEdition.customizedBoufbowler);
      }
      
      private function boufbowlersAvailabilityChangedHandler(param1:BoufbowlerEditionEvent) : void
      {
         this._view.updateBoufbowlerSelector(param1.boufbowlerEdition.boufbowlerBySkinId,param1.boufbowlerEdition.uniqueCharactersInClub,param1.boufbowlerEdition.classChangeAllowed,param1.boufbowlerEdition.customizedBoufbowler,param1.boufbowlerEdition.customizedBoufbowler.boufbowlerClass);
      }
      
      private function applicablePalettesChangedHandler(param1:BoufbowlerEditionEvent) : void
      {
         this._view.setApplicablePalettes(param1.boufbowlerEdition.applicablePalettes);
      }
      
      private function selectedPaletteChangedHandler(param1:BoufbowlerEditionEvent) : void
      {
         this._view.updatePalette(param1.boufbowlerEdition.currentPalette);
      }
      
      private function teammateClickHandler(param1:BoufbowlerClickedEvent) : void
      {
         var result:ValidationResult = null;
         if(param1.boufbowlerId.equals(this._boufbowlerEdition.customizedBoufbowler.id))
         {
            return;
         }
         this._view.commitName(this._boufbowlerEdition.customizedBoufbowler.name);
         if(this._boufbowlerEdition.modified)
         {
            // Role counts wait for the final OK, so that two players can trade roles.
            result = this._clubDataValidator.isValidCustomizedClubBoufbowler(this._boufbowlerEdition.customizedBoufbowler,this._boufbowlerEdition.customizedClub);
            if(!result.isValid)
            {
               dispatchToModules(MessageBoxEvent.infos(result.errorMessage,this._translator.getText(LangConstants.OK)));
               return;
            }
         }
         playSound(InterfaceSoundEvents.TEAMCUSTOMIZATION_BOUFBOWLER_CLICKED);
         this._boufbowlerEdition.selectBoufbowler(param1.boufbowlerId);
      }
      
      private function prevFieldPostureClickHandler(param1:MouseEvent) : void
      {
         dispatch(new Event(PREV_ANIMATION));
      }
      
      private function nextFieldPostureClickHandler(param1:MouseEvent) : void
      {
         dispatch(new Event(NEXT_ANIMATION));
      }
      
      private function validationClickHandler(param1:MouseEvent) : void
      {
         dispatch(new Event(OK_CLICKED));
      }
   }
}

