// Reuse complete-engine audio and explicit field/stem/phase serialization.
// DSP Lab owns compilation, subprocess transport and disposable workspaces.
// SPDX-License-Identifier: MIT
#define main hybrid_complete_engine_probe_main
#include "hybrid_engine_probe.cpp"
#undef main
#include <iostream>

int main(int argc,char** argv){
    if(argc!=2){std::fprintf(stderr,"Expected one fixed synthetic input path\n");return 2;}
    struct Case{int rate,partition;const char* scenario;};
    const Case cases[]={{44100,1,"fixed"},{44100,37,"fixed"},{44100,128,"fixed"},{44100,511,"fixed"},
        {44100,128,"neutral"},{44100,128,"dry"},{44100,128,"bypass"},{44100,128,"automation"},
        {44100,128,"reset"},{44100,128,"nonfinite"},{44100,128,"reprepare"},{44100,128,"suspend-restart"},
        {48000,128,"fixed"},{48000,37,"automation"}};
    std::fprintf(stderr,"[");
    for(std::size_t index=0;index<sizeof(cases)/sizeof(cases[0]);++index){
        const auto& c=cases[index];const auto metadata=std::string("engine-case-")+std::to_string(index)+".json";
        std::vector<std::string> values={argv[0],std::to_string(c.rate),std::to_string(c.partition),c.scenario,metadata,argv[1]};
        std::vector<char*> arguments;for(auto& value:values)arguments.push_back(value.data());
        const int status=hybrid_complete_engine_probe_main(int(arguments.size()),arguments.data());if(status)return status;
        std::ifstream stream(metadata);if(!stream){std::fprintf(stderr,"Metadata missing");return 2;}
        if(index)std::fprintf(stderr,",");std::cerr<<stream.rdbuf();
    }
    std::fprintf(stderr,"]\n");return std::fflush(stdout)==0?0:2;
}
