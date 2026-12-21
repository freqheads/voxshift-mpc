// VoxShift experimental Track B; coefficients audited in wet-provenance.json.
// Qualified domain: 48000 Hz only. No claim for other rates/blocks/hardware.
#pragma once
#include <array>
#include <cstdint>
namespace vox {
struct ReferenceWet {
    static constexpr bool pre=true;
    std::array<std::array<double,360>,2> delay{};
    std::array<std::array<double,25>,2> fir{};
    std::array<std::array<float,369>,2> dry{};
    std::array<double,2> dcX{},dcY{},sqX{},sqY{};
    std::array<double,3> startupState{-0.0072603984753314629,0.0073452288657257642,-8.305202993807298e-05};
    unsigned delayPos=0,firPos=0,dryPos=0;
    std::uint64_t clock=0;
    static constexpr std::array<double,25> taps{0.0017140436544028483,0.0013658751369813309,0.0012608050530540031,0.0015904108847894854,-0.0010404331520323072,0.0034108205266610418,-0.00052059971201269734,0.00031865810272786304,0.012503300253787656,-0.028279729999623009,-0.08496773938451381,0.51749366465093327,0.45874438938377077,-0.1460886945805136,0.020754553143899606,-0.013042325148112531,0.014644669723262232,-0.0073171910532791118,0.0066053704247204578,-0.0017671901052229669,0.0022224350584763119,0.0013886676192424272,0.001726716390511608,0.0016638674181142033,0.002207733738634855};
    static constexpr std::array<double,3> poles{0.99986922653806387,0.99648965450133753,0.45067667021587254};
    void reset(){ *this=ReferenceWet{}; }
    float color(int ch,float input){
        // Existing grain/STFT delay N=2048 plus 360 plus FIR peak 11=2419.
        double x=delay[ch][delayPos];delay[ch][delayPos]=input;
        fir[ch][firPos]=x;double v=0;
        for(unsigned k=0;k<25;++k)v+=taps[k]*fir[ch][(firPos+25-k)%25];
        double u=v-dcX[ch]+0.9950680977800199*dcY[ch];dcX[ch]=v;dcY[ch]=u;
        double q=u*u;double z=q-sqX[ch]+0.9998691088730915*sqY[ch];sqX[ch]=q;sqY[ch]=z;
        return static_cast<float>(0.9648510192601224*u+0.24084195433059702*z);
    }
    float dryDelay(int ch,float x){float y=dry[ch][dryPos];dry[ch][dryPos]=x;return y;}
    float startup()const{
        if(clock<33)return 0;
        return static_cast<float>(-1.7783604562282562e-06+startupState[0]+startupState[1]+startupState[2]);
    }
    void advance(){
        if(clock>=33)for(unsigned j=0;j<3;++j)startupState[j]*=poles[j];
        ++clock;delayPos=(delayPos+1)%360;firPos=(firPos+1)%25;dryPos=(dryPos+1)%369;
    }
};
}
