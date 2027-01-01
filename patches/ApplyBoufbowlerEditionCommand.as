package com.ankamagames.boufbowl.client.premiumservice.clubcustomisation.controller
{
   import com.ankamagames.boufbowl.client.application.messagebox.event.MessageBoxEvent;
   import com.ankamagames.boufbowl.client.club.model.ClubModel;
   import com.ankamagames.boufbowl.client.i18n.LangConstants;
   import com.ankamagames.boufbowl.client.match.strategic.model.IClubBoufbowlerModel;
   import com.ankamagames.boufbowl.client.premiumservice.boufbowlercustomisation.model.BoufbowlerEditionModel;
   import com.ankamagames.boufbowl.client.premiumservice.clubcustomisation.controller.datavalidation.ClubDataValidator;
   import com.ankamagames.boufbowl.client.premiumservice.clubcustomisation.controller.datavalidation.ValidationResult;
   import com.ankamagames.boufbowl.client.premiumservice.clubcustomisation.model.ClubEditionModel;
   import com.ankamagames.boufbowl.client.premiumservice.common.view.Views;
   import com.ankamagames.xgaming.utils.i18n.ITranslator;
   import com.ankamagames.xgaming.utils.injection.module.event.DisplayViewEvent;
   import org.robotlegs.utilities.modular.mvcs.ModuleCommand;
   
   public class ApplyBoufbowlerEditionCommand extends ModuleCommand
   {
      
      private var _boufbowlerEdition:BoufbowlerEditionModel;
      
      private var _clubEdition:ClubEditionModel;
      
      private var _clubDataValidator:ClubDataValidator;
      
      private var _currentClub:ClubModel;
      
      private var _translator:ITranslator;
      
      public function ApplyBoufbowlerEditionCommand(param1:BoufbowlerEditionModel, param2:ClubEditionModel, param3:ClubDataValidator, param4:ITranslator)
      {
         super();
         this._boufbowlerEdition = param1;
         this._clubEdition = param2;
         this._clubDataValidator = param3;
         this._translator = param4;
      }
      
      override public function execute() : void
      {
         var boufbowler:IClubBoufbowlerModel = null;
         if(!this._boufbowlerEdition.modified || this.isValid())
         {
            for each(boufbowler in this._boufbowlerEdition.editedBoufbowlers(this._clubEdition.customizedClub,true))
            {
               this._clubEdition.updateBoufbowler(boufbowler);
            }
            dispatch(new DisplayViewEvent(Views.CLUB_EDITOR_VIEW));
         }
      }
      
      private function isValid() : Boolean
      {
         var _loc1_:ValidationResult = this._clubDataValidator.isValidCustomizedClubBoufbowler(this._boufbowlerEdition.customizedBoufbowler,this._boufbowlerEdition.customizedClub);
         if(!_loc1_.isValid)
         {
            dispatchToModules(MessageBoxEvent.infos(_loc1_.errorMessage,this._translator.getText(LangConstants.OK)));
            return false;
         }
         return true;
      }
   }
}

