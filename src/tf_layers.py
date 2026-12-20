"""TensorFlow layers with explicit output-mask semantics for final-state encoders."""
from tensorflow import keras


@keras.utils.register_keras_serializable(package="CareerLens")
class FinalStateLSTM(keras.layers.LSTM):
    """Consume a timestep mask and return one vector per example."""

    @property
    def supports_masking(self):
        return True

    @supports_masking.setter
    def supports_masking(self, value):
        pass

    def compute_mask(self, inputs, previous_mask=None):
        return None


@keras.utils.register_keras_serializable(package="CareerLens")
class FinalStateBiLSTM(keras.layers.Bidirectional):
    """Combine two final states, which have no timestep axis to mask."""

    @property
    def supports_masking(self):
        return True

    @supports_masking.setter
    def supports_masking(self, value):
        pass

    def compute_mask(self, inputs, previous_mask=None):
        return None
