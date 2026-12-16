/**
 * Filpilote config component
 * Handle filpilote application configuration
 */
angular
.module('Cleep')
.directive('filpiloteConfigComponent', ['$rootScope', 'cleepService', 'toastService', 'filpiloteService', 'confirmService', '$mdDialog',
function($rootScope, cleepService, toastService, filpiloteService, confirmService, $mdDialog) {

    var filpiloteConfigController = function($scope) {
        var self = this;
        self.areas = [];
        self.areaName = undefined;
        self.selectedGpios = [
            { gpio: undefined, label: 'gpio1' },
            { gpio: undefined, label: 'gpio2' },
        ];
        self.selectedArea = undefined;
        self.MODES = [
            { label: 'Anti-frost', value: 'ANTIFROST'},
            { label: 'Comfort', value: 'COMFORT'},
            { label: 'Eco', value: 'ECO'},
            { label: 'Stop', value: 'STOP'},
        ];
        self.selectedMode = self.MODES[0].value;

        self.$onInit = function() {
            cleepService.reloadDevices();
        };

        $rootScope.$watchCollection(
            function() {
                return cleepService.devices;
            },
            function() {
                const devices = cleepService.getModuleDevices('filpilote');
                self.setAreas(devices);
            }
        );

        self.resetForm = function() {
            self.areaName = undefined;
            self.selectedGpios[0].gpio = undefined;
            self.selectedGpios[1].gpio = undefined;
            $scope.$broadcast('refresh-gpios');
        };

        self.isAddFormValid = function() {
            return !!(
                self.areaName
                && self.selectedGpios[0].gpio
                && self.selectedGpios[1].gpio
            );
        };

        self.setAreas = function(devices) {
            const areas = [];
            for (const area of devices) {
                areas.push({
                    title: area.name,
                    subtitle: 'Current mode: ' + self.getModeLabel(area.mode),
                    clicks: [
                        {
                            icon: 'pencil',
                            tooltip: 'Set mode',
                            click: self.openModeDialog,
                            meta: { area: area },
                        },
                        {
                            icon: 'delete',
                            style: 'md-accent',
                            click: self.deleteArea,
                            meta: { area: area },
                        },
                    ],
                });
            }
            self.areas = areas;
        };

        self.getModeLabel = function(mode) {
            for (const item of self.MODES) {
                if (mode === item.value) {
                    return item.label;
                }
            }
            return mode;
        };

        self.addArea = function() {
            if (!self.isAddFormValid()) {
                return;
            }
            filpiloteService.addArea(
                self.areaName,
                self.selectedGpios[0].gpio,
                self.selectedGpios[1].gpio
            )
                .then(function(response) {
                    if (response && response.error) {
                        return;
                    }
                    cleepService.reloadDevices();
                    self.resetForm();
                    toastService.success('Area added');
                });
        };

        self.deleteArea = function(area) {
            confirmService.open('Delete area "' + area.name + '"?', null, 'Delete')
                .then(function() {
                    return filpiloteService.deleteArea(area.uuid);
                })
                .then(function(response) {
                    if (!response || response.error) {
                        return;
                    }
                    cleepService.reloadDevices();
                    $scope.$broadcast('refresh-gpios');
                    toastService.success('Area deleted');
                })
                .catch(angular.noop);
        };

        self.setMode = function(area, mode) {
            filpiloteService.setMode(area.uuid, mode)
                .then(function(response) {
                    if (response && response.error) {
                        return;
                    }
                    cleepService.reloadDevices();
                    toastService.success('Mode "' + self.getModeLabel(mode) + '" applied');
                });
        };

        self.openModeDialog = function(area) {
            self.selectedArea = area;
            self.selectedMode = area.mode;

            return $mdDialog.show({
                controller: function() { return self; },
                controllerAs: '$ctrl',
                templateUrl: 'mode.dialog.html',
                clickOutsideToClose: true,
            }).then(function() {
                self.setMode(self.selectedArea, self.selectedMode);
            }).catch(angular.noop);
        };

        self.closeDialog = function(cancel) {
            if (cancel === true) {
                $mdDialog.cancel();
                return;
            }
            $mdDialog.hide();
        };
    };

    return {
        templateUrl: 'filpilote.config.html',
        replace: true,
        scope: true,
        controller: filpiloteConfigController,
        controllerAs: '$ctrl',
    };
}]);
