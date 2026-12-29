#pragma once
#include "AdaptiveVoiceTracker.h"
#include <array>
#include <cmath>
#include <iostream>

// Consumer regression policy: every actual eligible first-lag publication at
// known1kHz is counted, without a warmup/time/error exclusion. Missing evidence
// and invalid available frequencies stay separate from measured pitch error.
struct UpperBoundaryPublications {
    std::size_t publications=0;
    std::array<std::size_t,3> valid{},unavailable{},invalid{};
    std::array<double,3> maximumErrorCents{};
    void add(const vox::AdaptiveVoiceResult& r,double truth,std::size_t firstLag) {
        if(truth!=1000. || !r.fullRange.updated || !r.fullRangeSelection.voiced || r.yinSelectedLag!=firstLag)return;
        ++publications;
        const std::array<bool,3> available{r.fullRangeSelection.voiced,r.selected.available,r.confirmed.available};
        const std::array<double,3> hz{r.fullRangeSelection.frequencyHz,r.selected.frequencyHz,r.confirmed.frequencyHz};
        for(std::size_t i=0;i<hz.size();++i) {
            if(!available[i]){++unavailable[i];continue;}
            if(!std::isfinite(hz[i]) || hz[i]<=0.){++invalid[i];continue;}
            ++valid[i];maximumErrorCents[i]=std::max(maximumErrorCents[i],std::abs(1200.*std::log2(hz[i]/truth)));
        }
    }
    void print()const {
        constexpr const char* names[]{"near_global_selection","selected","confirmed"};
        std::cout<<"{\"eligible_publications\":"<<publications<<",\"streams\":{";
        for(std::size_t i=0;i<valid.size();++i){if(i)std::cout<<",";
            std::cout<<"\""<<names[i]<<"\":{\"valid_publications\":"<<valid[i]
                <<",\"unavailable_publications\":"<<unavailable[i]<<",\"invalid_available_publications\":"<<invalid[i]
                <<",\"maximum_absolute_error_cents\":"<<maximumErrorCents[i]<<"}";}
        std::cout<<"}}";
    }
};
