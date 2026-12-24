float smoothFloat(float state, float target, float decay) {
    // A fused decay with stagnation snapping is part of the measured model.
    return dsp_lab::runtime::smooth<float,dsp_lab::runtime::SmoothingForm::fusedDecay,
        dsp_lab::runtime::Settle::stagnation>(state,target,decay);
}
