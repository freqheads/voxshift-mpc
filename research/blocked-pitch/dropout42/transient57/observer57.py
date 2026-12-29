"""Read-only per-birth extension of the executed clean56 observer.

No production header is instrumented. The original 169 trace fields and model
table stream are unchanged; measurements go to a separate disposable stream.
"""

TABLE_FIELDS = ['first','last','endpoint_delta','rms','peak','crest','quarter0_rms',
                'quarter3_rms','absolute_linear_slope_per_cycle']
FIELDS = ['frame','generation','N','period','start']
for channel in ('l','r'):
    FIELDS += ['input_'+channel,'source_coefficient_energy_'+channel,
               'source_coefficient_peak_'+channel]
    for table in ('source','target'):
        FIELDS += [table+'_'+field+'_'+channel for field in TABLE_FIELDS]

METHOD = r'''
    static bool transient57(std::ostream& output,const RealtimeEngine& e,std::size_t frame) {
        const auto& g=e.generations_[std::size_t(e.current_)];
        if(!g.valid||g.captureSample!=frame)return true;
        std::array<double,47> row{};std::size_t at=0;
        const auto push=[&](double value){row[at++]=value;};
        push(double(frame));push(double(g.id));push(double(g.tableSize));push(g.period);push(g.start);
        const auto table=[&](const auto& values){
            const int n=g.tableSize,q=std::max(1,n/4);double energy=0.,peak=0.,q0=0.,q3=0.,absSum=0.,weightedAbs=0.;
            for(int i=0;i<n;++i){const double value=double(values[std::size_t(i)]),a=std::abs(value);
                energy+=value*value;peak=std::max(peak,a);absSum+=a;weightedAbs+=double(i)*a;
                if(i<q)q0+=value*value;if(i>=n-q)q3+=value*value;}
            const double meanIndex=.5*(n-1),denominator=double(n)*(double(n)*n-1.)/12.;
            const double rms=std::sqrt(energy/n);
            push(double(values[0]));push(double(values[std::size_t(n-1)]));
            push(double(values[0])-double(values[std::size_t(n-1)]));push(rms);push(peak);
            push(rms>0.?peak/rms:0.);push(std::sqrt(q0/q));push(std::sqrt(q3/q));
            push(denominator>0.?(weightedAbs-meanIndex*absSum)/denominator*n:0.);
        };
        for(std::size_t c=0;c<2;++c){const auto& model=g.channel[c];
            push(c?double(e.stems_.dryR):double(e.stems_.dryL));
            double energy=std::norm(model.spectrum[0]),peak=0.;
            for(int h=1;h<=g.maximumHarmonic;++h){energy+=2.*std::norm(model.spectrum[std::size_t(h)]);
                peak=std::max(peak,std::abs(model.spectrum[std::size_t(h)]));}
            push(energy/(double(g.tableSize)*g.tableSize));push(peak/g.tableSize);
            table(model.source);table(model.target);
        }
        if(at!=row.size())return false;
        output.write(reinterpret_cast<const char*>(row.data()),std::streamsize(sizeof(row)));return bool(output);
    }
'''


def build(original):
    """Return the source derivative, asserting each unique observer-only site."""
    replacements = [
        ('    static bool currentTables(', METHOD+'    static bool currentTables('),
        ('std::ofstream tables(tracePath+".tables56",std::ios::binary);',
         'std::ofstream transient(tracePath+".transient57",std::ios::binary);require(bool(transient),"Cannot open transient57 sidecar");std::ofstream tables(tracePath+".tables56",std::ios::binary);'),
        ('                require(vox::RealtimeEngineTestAccess::currentTables(tables,*engine,frame,tableRecords,tableBytes),"Cannot write owned current table bytes");',
         '                require(vox::RealtimeEngineTestAccess::currentTables(tables,*engine,frame,tableRecords,tableBytes),"Cannot write owned current table bytes");\n                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");'),
        ('        tables.close();require(bool(tables),"Current table dump close failed");',
         '        transient.close();require(bool(transient),"Transient57 sidecar close failed");\n        tables.close();require(bool(tables),"Current table dump close failed");'),
    ]
    for old,new in replacements:
        if original.count(old)!=1:raise ValueError('Unique clean56 observer site required: '+old[:70])
        original=original.replace(old,new,1)
    if len(FIELDS)!=47:raise ValueError('Fixed47-field sidecar required')
    return original
